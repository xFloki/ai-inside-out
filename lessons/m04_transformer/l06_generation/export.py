"""Export the data that the "Generation" page shows.

    uv run python -m lessons.m04_transformer.l06_generation.export

Needs the weights exported by the previous lesson (they are committed, so no training
is required) and the Tiny Shakespeare corpus (downloaded once, to measure how many
generated words are real). Takes about 12 minutes on 4 CPU cores, most of it in the
widest beam search and in ``tail.json``. Writes to
``web/public/data/m04_transformer/l06_generation/``:

* ``weights.bin`` + ``weights.tensors.json`` + ``model.json``: this lesson's own copy of the
  trained character GPT, so the page does not depend on another lesson's files.
* ``reference.json``: logits for a fixed prompt and the distribution every sampler setting
  must produce from them. The browser samplers are tested against these numbers.
* ``examples.json``: two prompts, and what every sampling setting leaves of the model's
  distribution for each. The numbers quoted on the page.
* ``sweep.json``: the same prompt generated at temperatures from 0 to 2, with measurements.
* ``tail.json``: what unlikely characters do to the word they land in (see ``tail.py``).
* ``beam.json``: beam search traces and how its output compares with sampling.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict

import numpy as np

from lessons.common.data import tiny_shakespeare
from lessons.common.export import export_dir, read_tensors, write_json, write_tensors
from lessons.common.seeds import make_rng, seed_everything
from lessons.m04_transformer.l06_generation.beam_search import beam_search, sequence_log_prob
from lessons.m04_transformer.l06_generation.examples import build_examples
from lessons.m04_transformer.l06_generation.sampling import (
    SamplingConfig,
    entropy_bits,
    generate,
    next_token_probs,
)
from lessons.m04_transformer.l06_generation.tail import measure_tail
from lessons.m04_transformer.l06_generation.tiny_gpt import TinyGPT

LESSON = "m04_transformer/l06_generation"
SOURCE_LESSON = "m04_transformer/l05_build_a_gpt"
SEED = 0

PROMPT = "ROMEO:\n"
REFERENCE_PROMPT = "First Citizen:\nWe are accounted poor citizens, the p"
SWEEP_TEMPERATURES = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.5, 2.0)
SWEEP_LENGTH = 600
BEAM_PROMPT = "KING RICHARD III:\n"
BEAM_TREE = {"width": 3, "steps": 14}
BEAM_WIDTHS = (1, 2, 4, 8)
BEAM_LENGTH = 60

REFERENCE_CASES = {
    "plain": SamplingConfig(),
    "greedy": SamplingConfig(temperature=0.0),
    "cold": SamplingConfig(temperature=0.5),
    "hot": SamplingConfig(temperature=1.5),
    "top_k_5": SamplingConfig(top_k=5),
    "top_p_90": SamplingConfig(top_p=0.9),
    "penalty": SamplingConfig(repetition_penalty=1.5),
    "combined": SamplingConfig(temperature=0.8, top_k=20, top_p=0.95, repetition_penalty=1.2),
}


def copy_weights() -> dict:
    """Copy the final checkpoint of the previous lesson into this lesson's data folder."""
    source = export_dir(SOURCE_LESSON)
    if not (source / "model.json").exists():
        raise SystemExit(
            f"{source} has no model.json. Export the previous lesson first:\n"
            "  uv run python -m lessons.m04_transformer.l05_build_a_gpt.export"
        )
    info = json.loads((source / "model.json").read_text(encoding="utf-8"))["data"]
    final = info["checkpoints"][-1]
    manifest = json.loads((source / f"{final['name']}.tensors.json").read_text(encoding="utf-8"))
    write_tensors(
        LESSON,
        "weights",
        read_tensors(SOURCE_LESSON, final["name"]),
        dtype="int8",
        seed=SEED,
        meta={"step": final["step"], "scales": manifest["meta"]["scales"], "source": SOURCE_LESSON},
    )
    model_info = {
        "config": info["config"],
        "n_params": info["n_params"],
        "vocab": info["vocab"],
        "step": final["step"],
        "val_loss": final["val_loss_int8"],
        "source": SOURCE_LESSON,
    }
    write_json(LESSON, "model", model_info, seed=SEED)
    return model_info


def build_reference(model: TinyGPT) -> dict:
    """Logits for one prompt and the distribution each setting turns them into."""
    ids = model.encode(REFERENCE_PROMPT)
    logits = model.logits(ids)
    cases = [
        {"name": name, "config": asdict(config), "probs": next_token_probs(logits, ids, config)}
        for name, config in REFERENCE_CASES.items()
    ]
    return {"prompt": REFERENCE_PROMPT, "ids": ids, "logits": logits, "cases": cases}


def text_measurements(text: str, known_words: set[str]) -> dict:
    """Two symptoms of bad sampling: text that loops, and text that is not made of words."""
    words = re.findall(r"[a-z']+", text.lower())
    real = sum(word in known_words for word in words) / max(1, len(words))
    n = 12  # a 12-character chunk that already appeared earlier means the text is repeating itself
    chunks = [text[i : i + n] for i in range(len(text) - n + 1)]
    seen: set[str] = set()
    repeated = 0
    for chunk in chunks:
        repeated += chunk in seen
        seen.add(chunk)
    return {"real_word_rate": real, "repeat_rate": repeated / max(1, len(chunks))}


def build_sweep(model: TinyGPT, known_words: set[str]) -> dict:
    """Generate from the same prompt at each temperature and measure what comes out."""
    prompt_ids = model.encode(PROMPT)
    rows = []
    for temperature in SWEEP_TEMPERATURES:
        config = SamplingConfig(temperature=temperature)
        entropies = []

        def logits_fn(ids, config=config, entropies=entropies):
            logits = model.logits(ids)
            entropies.append(entropy_bits(next_token_probs(logits, ids, config)))
            return logits

        ids = generate(logits_fn, prompt_ids, SWEEP_LENGTH, config, make_rng(SEED))
        new_ids = ids[len(prompt_ids) :]
        text = model.decode(new_ids)
        rows.append(
            {
                "temperature": temperature,
                "text": text[:200],
                "entropy_bits": float(np.mean(entropies)),
                # How likely the model itself (at temperature 1) finds what was written.
                "log_prob_per_char": sequence_log_prob(model.logits, prompt_ids, new_ids)
                / len(new_ids),
                **text_measurements(text, known_words),
            }
        )
    return {"prompt": PROMPT, "length": SWEEP_LENGTH, "rows": rows}


def build_beam(model: TinyGPT, known_words: set[str]) -> dict:
    """A small search tree to step through, and beam search against sampling on a longer text."""
    prompt_ids = model.encode(BEAM_PROMPT)
    _, history = beam_search(model.logits, prompt_ids, BEAM_TREE["width"], BEAM_TREE["steps"])
    tree = [[{**c, "char": model.vocab[c["token"]]} for c in candidates] for candidates in history]

    def row(kind: str, new_ids: list[int], log_prob: float, **extra) -> dict:
        text = model.decode(new_ids)
        return {
            "kind": kind,
            "text": text,
            "log_prob": log_prob,
            **text_measurements(text, known_words),
            **extra,
        }

    comparison = []
    for width in BEAM_WIDTHS:
        beams, _ = beam_search(model.logits, prompt_ids, width, BEAM_LENGTH)
        comparison.append(row("beam", beams[0][0], beams[0][1], width=width))
    config = SamplingConfig(temperature=0.8)
    for seed in range(3):
        ids = generate(model.logits, prompt_ids, BEAM_LENGTH, config, make_rng(seed))
        new_ids = ids[len(prompt_ids) :]
        log_prob = sequence_log_prob(model.logits, prompt_ids, new_ids)
        comparison.append(row("sample", new_ids, log_prob, temperature=0.8, seed=seed))
    return {
        "prompt": BEAM_PROMPT,
        "tree": {"width": BEAM_TREE["width"], "steps": tree},
        "length": BEAM_LENGTH,
        "comparison": comparison,
    }


def main() -> None:
    seed_everything(SEED)
    copy_weights()
    model = TinyGPT.load()
    known_words = set(re.findall(r"[a-z']+", tiny_shakespeare().lower()))

    write_json(LESSON, "reference", build_reference(model), seed=SEED, digits=7)
    write_json(LESSON, "examples", {"examples": build_examples(model)}, seed=SEED, digits=8)
    sweep = build_sweep(model, known_words)
    write_json(LESSON, "sweep", sweep, seed=SEED)
    write_json(LESSON, "tail", measure_tail(model, PROMPT, known_words), seed=SEED)
    beam = build_beam(model, known_words)
    write_json(LESSON, "beam", beam, seed=SEED)

    for r in sweep["rows"]:
        print(
            f"T={r['temperature']:.1f}  real words {r['real_word_rate']:.0%}  "
            f"repeats {r['repeat_rate']:.0%}  {r['text'][:50]!r}"
        )
    for r in beam["comparison"]:
        label = f"beam {r['width']}" if r["kind"] == "beam" else f"sample {r['seed']}"
        print(f"{label:9s} log p {r['log_prob']:7.1f}  {r['text'][:50]!r}")


if __name__ == "__main__":
    main()
