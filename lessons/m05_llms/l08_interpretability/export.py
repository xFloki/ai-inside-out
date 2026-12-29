"""Export the data that the "Interpretability" page shows.

    uv run python -m lessons.m05_llms.l08_interpretability.export

Writes to web/public/data/m05_llms/l08_interpretability/. Running it twice gives identical
files. Needs GPT-2 small (about 550 MB, downloaded on the first run) and Tiny Shakespeare;
takes about 3 minutes on 4 CPU cores, most of it training the sparse autoencoder.

* ``lens.json``: the logit lens on six sentences: the top guesses at every layer and position.
* ``probe.json``: accuracy of a linear probe for "is the subject plural?" at every layer.
* ``patch.json``: the probability of "Mary" when one block's addition comes from another sentence.
* ``sae.json``: a 2,048-feature sparse autoencoder on block 6: its quality and twelve features
  with the text that activates them most.
"""

from __future__ import annotations

import torch

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l08_interpretability.logit_lens import (
    MODEL_ID,
    SENTENCES,
    encode,
    first_layer_with_answer,
    load_gpt2,
    logit_lens,
    read_lens,
    residual_stream,
)
from lessons.m05_llms.l08_interpretability.patch import run as run_patching
from lessons.m05_llms.l08_interpretability.probe import (
    build_sentences,
    last_token_streams,
    probe_accuracy,
)
from lessons.m05_llms.l08_interpretability.sae import (
    LAYER,
    N_WINDOWS,
    UNSEEN_START,
    collect_activations,
    normalize,
    sae_report,
    top_examples,
    train_sae,
)

LESSON = "m05_llms/l08_interpretability"
SEED = 0
N_PROBE, N_PROBE_TRAIN = 400, 300
N_SHOWN_FEATURES = 12


def build_lens(model, tokenizer, sentences=SENTENCES) -> dict:
    out = []
    for sid, text in sentences:
        ids = encode(tokenizer, text)
        lens = read_lens(logit_lens(model, residual_stream(model, ids)), tokenizer)
        out.append(
            {
                "id": sid,
                "text": text,
                "tokens": [tokenizer.decode([i]) for i in ids],
                "first_layer": first_layer_with_answer(lens["answer_rank"]),
                **lens,
            }
        )
    return {"model": MODEL_ID, "n_layer": len(model.transformer.h), "sentences": out}


def build_probe(model, tokenizer) -> dict:
    rng = seed_everything(SEED)
    sentences, labels = build_sentences(N_PROBE, rng)
    features = last_token_streams(model, tokenizer, sentences)
    return {
        "n_train": N_PROBE_TRAIN,
        "n_test": N_PROBE - N_PROBE_TRAIN,
        "examples": [{"text": s, "plural": bool(y)} for s, y in zip(sentences[:4], labels[:4])],
        **probe_accuracy(features, labels, N_PROBE_TRAIN, rng),
    }


def build_sae(model, tokenizer) -> dict:
    seed_everything(SEED)
    activations, ids = collect_activations(model, tokenizer)
    x = normalize(activations)
    sae = train_sae(x)
    unseen = normalize(
        collect_activations(model, tokenizer, UNSEEN_START, N_WINDOWS // 2)[0], activations
    )
    with torch.no_grad():
        frequency = (sae.encode(x) > 0).float().mean(dim=0)
    # Which features to show: of the 300 that fire most often (but on under 5% of tokens),
    # every 25th. A fixed rule, so nobody picked the pretty ones.
    order = [int(f) for f in frequency.argsort(descending=True, stable=True) if frequency[f] < 0.05]
    shown = order[:300:25][:N_SHOWN_FEATURES]

    def text(a: int, b: int) -> str:
        return tokenizer.decode(ids[max(a, 0) : b])

    features = [
        {
            "id": feature,
            "frequency": float(frequency[feature]),
            "examples": [
                {
                    "before": text(i - 6, i),
                    "token": text(i, i + 1),
                    "after": text(i + 1, i + 3),
                    "activation": a,
                }
                for i, a in top_examples(sae, x, feature)
            ],
        }
        for feature in shown
    ]
    return {
        "layer": LAYER,
        "n_tokens": len(x),
        "d_model": x.shape[1],
        "report": sae_report(sae, x),
        "held_out": sae_report(sae, unseen),  # 10,200 tokens from other plays
        "features": features,
    }


def main() -> None:
    seed_everything(SEED)
    model, tokenizer = load_gpt2()
    meta = {"kind": "real", "model": MODEL_ID}
    write_json(LESSON, "lens", build_lens(model, tokenizer), seed=SEED, digits=3, meta=meta)
    write_json(LESSON, "probe", build_probe(model, tokenizer), seed=SEED, digits=3, meta=meta)
    write_json(LESSON, "patch", run_patching(model, tokenizer), seed=SEED, digits=3, meta=meta)
    write_json(LESSON, "sae", build_sae(model, tokenizer), seed=SEED, digits=3, meta=meta)
    print(f"Exported data for {LESSON}")


if __name__ == "__main__":
    main()
