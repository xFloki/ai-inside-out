"""Export the data that the "Efficient inference" page shows.

    uv run python -m lessons.m05_llms.l06_efficient_inference.export

Writes to web/public/data/m05_llms/l06_efficient_inference/. Running it twice gives identical
files. Needs GPT-2 small (about 550 MB, downloaded on the first run); takes about 4 minutes on
4 CPU cores.

* ``weights.bin`` + ``weights.tensors.json``: 16 rows of three real weight matrices, which the
  page quantizes live.
* ``matrices.json``: facts about those three matrices and the error of every setting on the
  whole matrix.
* ``drift.json``: what the whole model does at every setting: size, perplexity, drift from the
  original, next-token probabilities and continuations for four prompts; and which part of the model
  does the harm at 4 bits.
* ``check.json``: codes computed here, which the site's own quantizer is tested against.
"""

from __future__ import annotations

import numpy as np
import torch

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l06_efficient_inference.gpt2_drift import (
    BITS,
    EMBEDDING_BITS,
    MODEL_ID,
    PROMPTS,
    SCHEMES,
    Gpt2Lab,
    as_rows,
    is_embedding,
    log_probs,
)
from lessons.m05_llms.l06_efficient_inference.quantize import (
    BLOCK,
    levels_used,
    quantize,
    round_trip,
    signal_to_noise_db,
)

LESSON = "m05_llms/l06_efficient_inference"
SEED = 0
N_ROWS = 16
TOP_K = 6
MATRICES = [
    ("attn_0", "transformer.h.0.attn.c_attn.weight", "Attention, block 0 (query, key, value)"),
    ("mlp_5", "transformer.h.5.mlp.c_fc.weight", "MLP, block 5 (first layer)"),
    ("wte", "transformer.wte.weight", "Token embeddings"),
]


def build_matrices(lab: Gpt2Lab, rng: np.random.Generator) -> tuple[dict, dict]:
    """Sampled rows of three matrices, and what every setting does to each whole matrix."""
    samples, facts = {}, []
    for key, name, label in MATRICES:
        w = as_rows(name, lab.original[name])  # (rows, columns)
        rows = np.sort(rng.choice(w.shape[0], size=N_ROWS, replace=False))
        samples[key] = w[rows]
        errors = {
            scheme: [signal_to_noise_db(w, round_trip(w, bits, scheme)) for bits in BITS]
            for scheme in ("tensor", "row", "block")
        }
        facts.append(
            {
                "key": key,
                "name": name,
                "label": label,
                "is_embedding": is_embedding(name),
                "shape": list(w.shape),
                "rows": rows,
                "max_abs": float(np.abs(w).max()),
                "std": float(w.std()),
                "snr_db": errors,
                "levels_used": [levels_used(quantize(w, bits)[0]) for bits in BITS if bits <= 8],
            }
        )
    return samples, {
        "bits": BITS,
        "schemes": SCHEMES,
        "block": BLOCK,
        "embedding_bits": EMBEDDING_BITS,
        "matrices": facts,
    }


@torch.no_grad()
def build_drift(lab: Gpt2Lab) -> dict:
    """Size, perplexity, drift and prompt outputs for the original and every setting."""
    lab.load(None)
    prompts = []
    for pid, text in PROMPTS:
        logp = log_probs(lab.model, lab.encode(text))[-1]  # (vocab,) after the last token
        top = logp.topk(TOP_K).indices
        prompts.append(
            {
                "id": pid,
                "text": text,
                "top_ids": top,
                "top_tokens": [lab.tokenizer.decode([i]) for i in top.tolist()],
                "original": {"probs": logp[top].exp(), "continuation": lab.continue_text(text)},
                "quantized": {scheme: [] for scheme in SCHEMES},
            }
        )
    original = {"size_mb": lab.size_mb, **lab.measure()}

    settings = {scheme: [] for scheme in SCHEMES}
    for scheme in SCHEMES:
        for bits in BITS:
            size_mb = lab.load(bits, scheme)
            settings[scheme].append(
                {
                    "bits": bits,
                    "size_mb": size_mb,
                    "bits_per_weight": size_mb / lab.size_mb * 32,
                    **lab.measure(),
                }
            )
            for prompt in prompts:
                logp = log_probs(lab.model, lab.encode(prompt["text"]))[-1]
                best = int(logp.argmax())
                prompt["quantized"][scheme].append(
                    {
                        "probs": logp[prompt["top_ids"]].exp(),
                        "top_token": lab.tokenizer.decode([best]),
                        "top_prob": float(logp[best].exp()),
                        "continuation": lab.continue_text(prompt["text"]),
                    }
                )
            print(
                f"  {scheme:6s} {bits:2d} bits: perplexity {settings[scheme][-1]['perplexity']:.1f}"
            )
    lab.load(None)
    for prompt in prompts:
        del prompt["top_ids"]
    return {
        "model": MODEL_ID,
        "n_parameters": sum(
            v.numel() for k, v in lab.original.items() if k != "lm_head.weight" and v.ndim <= 2
        ),
        "n_eval_tokens": len(lab.eval_ids),
        "bits": BITS,
        "schemes": SCHEMES,
        "original": original,
        "settings": settings,
        "prompts": prompts,
        "blame": {scheme: lab.blame(4, scheme) for scheme in ("tensor", "row", "block")},
    }


def build_check(samples: dict[str, np.ndarray]) -> dict:
    """Codes from this file's quantizer, for the site's TypeScript port to be tested against."""
    hand = np.array([[0.12, -0.5, 0.33, 0.9]])
    row = samples["mlp_5"][:1]  # (1, 768)
    return {
        "hand": {"weights": hand[0], "bits": 3, "codes": quantize(hand, 3)[0][0]},
        "row": {
            "matrix": "mlp_5",
            "bits": 4,
            "row_codes": quantize(row, 4, axis=1)[0][0],
            "block_codes": quantize(row.reshape(-1, BLOCK), 4, axis=1)[0].reshape(-1),
            "row_snr_db": signal_to_noise_db(row, round_trip(row, 4, "row")),
        },
    }


def main() -> None:
    rng = seed_everything(SEED)
    lab = Gpt2Lab()
    samples, facts = build_matrices(lab, rng)
    meta = {"kind": "real", "model": MODEL_ID}
    write_tensors(LESSON, "weights", samples, seed=SEED, meta=meta)
    write_json(LESSON, "matrices", facts, seed=SEED, digits=4, meta=meta)
    write_json(LESSON, "check", build_check(samples), seed=SEED, digits=None, meta=meta)
    write_json(LESSON, "drift", build_drift(lab), seed=SEED, digits=4, meta=meta)
    print(f"Exported data for {LESSON}")


if __name__ == "__main__":
    main()
