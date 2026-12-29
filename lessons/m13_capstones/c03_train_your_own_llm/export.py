"""Turn the training run into the files the page loads.

    uv run python -m lessons.m13_capstones.c03_train_your_own_llm.train     # once, about 1 hour
    uv run python -m lessons.m13_capstones.c03_train_your_own_llm.export

Files written to web/public/data/m13_capstones/c03_train_your_own_llm/:

* step_<n>.bin + .tensors.json: the weights of three checkpoints as int8 (2 MB each).
* model.json: configuration, tokenizer, and what a second implementation must reproduce.
* run.json: the cleaning report, the loss curve, and the same prompt continued at every checkpoint.
* tokens.json: how many tokens the held-out stories take at each vocabulary size.
* evaluation.json: the output of ``evaluate.py``.
"""

from __future__ import annotations

import json

import numpy as np

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import make_rng, seed_everything
from lessons.m13_capstones.c03_train_your_own_llm.data import load_corpus
from lessons.m13_capstones.c03_train_your_own_llm.evaluate import evaluate, skills_by_step
from lessons.m13_capstones.c03_train_your_own_llm.inference import (
    Params,
    Session,
    dequantize,
    quantize,
    write,
)
from lessons.m13_capstones.c03_train_your_own_llm.model import load_checkpoint
from lessons.m13_capstones.c03_train_your_own_llm.tokenizer import Tokenizer
from lessons.m13_capstones.c03_train_your_own_llm.train import MAX_STEPS, run_dir

LESSON = "m13_capstones/c03_train_your_own_llm"
SEED = 0
PROMPT = "Once upon a time, there was a little dog named"
VOCAB_SIZES = (256, 512, 1024)
IN_BROWSER = (300, 3000, MAX_STEPS)


def load_int8(path) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], int]:
    model = load_checkpoint(path)
    ints, scales = {}, {}
    for name, tensor in model.state_dict().items():
        ints[name], scales[name] = quantize(tensor.numpy())
    return ints, scales, model.config.n_head


def export_weights(step: int, ints: dict, scales: dict) -> None:
    # Two dtypes, two files: int8 for the weights and float32 for one scale per row.
    write_tensors(
        LESSON, f"step_{step:05d}", dict(ints), dtype="int8", seed=SEED, meta={"step": step}
    )
    write_tensors(
        LESSON,
        f"step_{step:05d}_scales",
        {name: scale.astype(np.float32) for name, scale in scales.items()},
        seed=SEED,
        meta={"step": step},
    )


def reference(params: Params, n_head: int, tokenizer: Tokenizer) -> dict:
    """Logits and a greedy continuation the TypeScript version is tested against."""
    ids = [0, *tokenizer.encode(PROMPT)]
    session = Session(params, n_head)
    for token in ids:
        logits = session.step(token)
    return {
        "prompt": PROMPT,
        "ids": ids,
        "logits": logits,
        "greedy": tokenizer.decode(write(params, n_head, ids, 40, temperature=0)),
    }


def token_counts(tokenizer: Tokenizer, stories: list[str]) -> list[dict]:
    """The merges are learned in order, so a smaller vocabulary is a prefix of a larger one."""
    text = stories[:200]
    characters = sum(map(len, text))
    rows = [{"vocab": len(tokenizer.alphabet) + 1, "characters_per_token": 1.0}]
    for size in VOCAB_SIZES:
        smaller = Tokenizer(
            tokenizer.alphabet, tokenizer.merges[: size - 1 - len(tokenizer.alphabet)]
        )
        tokens = sum(len(smaller.encode(story)) for story in text)
        rows.append({"vocab": size, "characters_per_token": characters / tokens})
    return rows


def main() -> None:
    seed_everything(SEED)
    folder = run_dir()
    if not (folder / "log.json").exists():
        raise SystemExit(
            f"No finished training run in {folder}. Train the model first:\n"
            "  uv run python -m lessons.m13_capstones.c03_train_your_own_llm.train"
        )
    log = json.loads((folder / "log.json").read_text(encoding="utf-8"))
    tokenizer = Tokenizer.load(folder / "tokenizer.json")
    corpus = load_corpus()

    samples, n_head = [], 0
    params: Params = {}
    for step in log["checkpoints"]:
        ints, scales, n_head = load_int8(folder / f"step_{step:05d}.pt")
        params = {name: dequantize(ints[name], scales[name]) for name in ints}
        if step in IN_BROWSER:
            export_weights(step, ints, scales)
        ids = [0, *tokenizer.encode(PROMPT)]
        written = write(params, n_head, ids, 60, temperature=0.8, rng=make_rng(SEED))
        evals = next(entry for entry in log["evals"] if entry["step"] == step)
        samples.append(
            {"step": step, "val_loss": evals["val_loss"], "text": tokenizer.decode(written)}
        )

    # ``params`` is now the last checkpoint: the trained model.
    write_json(
        LESSON,
        "model",
        {
            "config": log["config"],
            "checkpoints": IN_BROWSER,
            "alphabet": "".join(tokenizer.alphabet),
            "merges": [list(pair) for pair in tokenizer.merges],
            "reference": reference(params, n_head, tokenizer),
        },
        seed=SEED,
        digits=6,
    )
    write_json(
        LESSON,
        "run",
        {
            "cleaning": corpus.report,
            "stories": {"train": len(corpus.train), "val": len(corpus.val)},
            "tokens": {"train": log["train_tokens"], "val": log["val_tokens"]},
            "batch_size": log["batch_size"],
            "max_steps": log["max_steps"],
            "minutes": round(log["seconds"] / 60),
            "evals": log["evals"],
            "prompt": PROMPT,
            "samples": samples,
        },
        seed=SEED,
    )
    write_json(LESSON, "tokens", {"rows": token_counts(tokenizer, corpus.val)}, seed=SEED, digits=3)
    evaluation = evaluate() | {"by_step": skills_by_step(log["checkpoints"], tokenizer)}
    write_json(LESSON, "evaluation", evaluation, seed=SEED, digits=4)
    print(f"Wrote weights, model, run, tokens and evaluation for {LESSON}")


if __name__ == "__main__":
    main()
