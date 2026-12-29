"""Turn the training checkpoints into the files the lesson page loads.

    uv run python -m lessons.m04_transformer.l05_build_a_gpt.train     # once, about 30 minutes
    uv run python -m lessons.m04_transformer.l05_build_a_gpt.export

Writes to ``web/public/data/m04_transformer/l05_build_a_gpt/``:

* ``step_<n>.bin`` + ``step_<n>.tensors.json``: the weights at each checkpoint, stored
  as int8 with one scale per array (0.8 MB instead of 3.3 MB as float32).
* ``model.json``: configuration, vocabulary, loss curves, and for every checkpoint its
  losses and a sample of text.
* ``reference.json``: logits, attention rows and a greedy continuation for a fixed prompt.
  The browser model is tested against these numbers, so the page cannot drift from Python.

Everything measured here uses the int8 weights, because that is the model the page runs.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import make_rng, seed_everything
from lessons.m04_transformer.l05_build_a_gpt.data import CharTokenizer, load_corpus
from lessons.m04_transformer.l05_build_a_gpt.inference import (
    Params,
    cross_entropy,
    dequantize,
    early_readout,
    forward,
    generate,
    quantize,
)
from lessons.m04_transformer.l05_build_a_gpt.model import load_checkpoint
from lessons.m04_transformer.l05_build_a_gpt.train import checkpoint_dir

LESSON = "m04_transformer/l05_build_a_gpt"
SEED = 0

SAMPLE_PROMPT = "ROMEO:\n"
SAMPLE_LENGTH = 240
SAMPLE_TEMPERATURE = 0.8
REFERENCE_PROMPT = "First Citizen:\nBefore we proceed any further, hear me sp"
VAL_WINDOWS = 64


def checkpoint_name(step: int) -> str:
    return f"step_{step:05d}"


def quantized_params(path: Path) -> tuple[dict[str, np.ndarray], dict[str, float], dict]:
    """Read a checkpoint and return its weights as int8 arrays, their scales and the config."""
    model, checkpoint = load_checkpoint(path)
    ints, scales = {}, {}
    for name, tensor in model.state_dict().items():
        ints[name], scales[name] = quantize(tensor.numpy())
    return ints, scales, checkpoint["config"]


def validation_loss(params: Params, val_ids: np.ndarray, n_head: int) -> float:
    """Loss on fixed windows of held-out text, with the weights the browser will run."""
    block_size = params["wpe.weight"].shape[0]
    rng = make_rng(SEED)
    starts = rng.integers(0, len(val_ids) - block_size - 1, size=VAL_WINDOWS)
    losses = []
    for s in starts:
        logits = forward(params, val_ids[s : s + block_size], n_head)["logits"]
        losses.append(cross_entropy(logits, val_ids[s + 1 : s + block_size + 1]))
    return float(np.mean(losses))


def reference(params: Params, tokenizer: CharTokenizer, n_head: int, prompt: str) -> dict:
    """Numbers a second implementation must reproduce for ``prompt``."""
    ids = tokenizer.encode(prompt)
    trace = forward(params, np.array(ids), n_head)
    readout = early_readout(params, trace)[:, -1, :]  # (stops, V) at the last position
    greedy = generate(params, ids, 48, n_head)[len(ids) :]
    return {
        "logits_last": trace["logits"][-1],
        "attention_last": [layer["attention"][:, -1, :] for layer in trace["layers"]],
        "readout_top": readout.argmax(axis=-1),
        "readout_top_prob": readout.max(axis=-1),
        "greedy": tokenizer.decode(greedy),
    }


def export_all(ckpt_dir: Path, tokenizer: CharTokenizer, val_ids: np.ndarray) -> dict:
    """Export every checkpoint listed in ``ckpt_dir/log.json``. Returns the ``model.json`` payload."""
    log = json.loads((ckpt_dir / "log.json").read_text(encoding="utf-8"))
    evals = {entry["step"]: entry for entry in log["evals"]}
    prompt = [ch for ch in SAMPLE_PROMPT if ch in tokenizer.char_to_id]
    reference_prompt = "".join(ch for ch in REFERENCE_PROMPT if ch in tokenizer.char_to_id)

    checkpoints, references, config = [], [], {}
    for step in log["checkpoints"]:
        name = checkpoint_name(step)
        ints, scales, config = quantized_params(ckpt_dir / f"{name}.pt")
        write_tensors(
            LESSON, name, ints, dtype="int8", seed=SEED, meta={"step": step, "scales": scales}
        )
        params = {key: dequantize(ints[key], scales[key]) for key in ints}
        n_head = config["n_head"]
        sample = generate(
            params,
            tokenizer.encode(prompt),
            SAMPLE_LENGTH,
            n_head,
            rng=make_rng(SEED),
            temperature=SAMPLE_TEMPERATURE,
        )
        checkpoints.append(
            {
                "name": name,
                "step": step,
                "train_loss": evals[step]["train_loss"],
                "val_loss": evals[step]["val_loss"],
                "val_loss_int8": validation_loss(params, val_ids, n_head),
                "sample": tokenizer.decode(sample),
            }
        )
        if step in (log["checkpoints"][0], log["checkpoints"][-1]):
            references.append(
                {"name": name, **reference(params, tokenizer, n_head, reference_prompt)}
            )

    model_info = {
        "config": {
            key: config[key] for key in ("vocab_size", "block_size", "n_layer", "n_head", "d_model")
        },
        "n_params": log["config"]["n_params"],
        "vocab": tokenizer.chars,
        "training": {
            "batch_size": log["batch_size"],
            "max_steps": log["max_steps"],
            "seconds": log["seconds"],
        },
        "sample_prompt": "".join(prompt),
        "sample_temperature": SAMPLE_TEMPERATURE,
        "checkpoints": checkpoints,
        "train_curve": log["train_curve"],
        "evals": {
            "step": [entry["step"] for entry in log["evals"]],
            "train_loss": [entry["train_loss"] for entry in log["evals"]],
            "val_loss": [entry["val_loss"] for entry in log["evals"]],
        },
    }
    write_json(LESSON, "model", model_info, seed=SEED)
    write_json(
        LESSON,
        "reference",
        {"prompt": reference_prompt, "checkpoints": references},
        seed=SEED,
        digits=6,
    )
    return model_info


def main() -> None:
    seed_everything(SEED)
    ckpt_dir = checkpoint_dir()
    if not (ckpt_dir / "log.json").exists():
        raise SystemExit(
            f"No training log in {ckpt_dir}. Train the model first:\n"
            "  uv run python -m lessons.m04_transformer.l05_build_a_gpt.train"
        )
    tokenizer, _, val_ids = load_corpus()
    info = export_all(ckpt_dir, tokenizer, val_ids)
    for entry in info["checkpoints"]:
        print(
            f"{entry['name']}  val {entry['val_loss']:.3f}  int8 {entry['val_loss_int8']:.3f}  "
            f"{entry['sample'][:60]!r}"
        )


if __name__ == "__main__":
    main()
