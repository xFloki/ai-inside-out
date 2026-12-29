"""Train the character-level GPT on Tiny Shakespeare and save checkpoints along the way.

    uv run python -m lessons.m04_transformer.l05_build_a_gpt.train

About 40 minutes on a 4-core laptop CPU, no GPU needed. Checkpoints and the loss
log land in ``.cache/m04_transformer/l05_build_a_gpt/``; ``export.py`` turns them
into the files the lesson page loads. ``--steps 500`` gives a quick look (about 2 minutes)
and keeps its checkpoints in a folder of its own.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch

from lessons.common.data import cache_dir
from lessons.common.seeds import make_rng, seed_everything
from lessons.m04_transformer.l05_build_a_gpt.data import get_batch, load_corpus
from lessons.m04_transformer.l05_build_a_gpt.model import (
    GPT,
    GPTConfig,
    load_checkpoint,
    save_checkpoint,
)

LESSON = "m04_transformer/l05_build_a_gpt"
SEED = 0

MAX_STEPS = 8000
BATCH_SIZE = 32
MAX_LR = 1e-3
MIN_LR = 1e-4
WARMUP_STEPS = 100
# Log-spaced, because most of what the model learns it learns early.
CHECKPOINT_STEPS = (0, 25, 100, 250, 500, 1000, 2000, 4000, 8000)
EVAL_EVERY = 250
EVAL_BATCHES = 40


def checkpoint_dir() -> Path:
    path = cache_dir() / LESSON
    path.mkdir(parents=True, exist_ok=True)
    return path


def checkpoint_path(step: int) -> Path:
    return checkpoint_dir() / f"step_{step:05d}.pt"


# region: lr_schedule
def learning_rate(step: int, max_steps: int) -> float:
    """Linear warm-up for the first steps, then a cosine slide from MAX_LR down to MIN_LR."""
    if step < WARMUP_STEPS:
        return MAX_LR * (step + 1) / WARMUP_STEPS
    progress = (step - WARMUP_STEPS) / max(1, max_steps - WARMUP_STEPS)
    return MIN_LR + 0.5 * (MAX_LR - MIN_LR) * (1 + math.cos(math.pi * progress))


# endregion


@torch.no_grad()
def estimate_loss(model: GPT, ids: np.ndarray, *, batches: int = EVAL_BATCHES) -> float:
    """Average loss over the same ``batches`` random windows every time it is called."""
    model.eval()
    rng = make_rng(1234)  # fixed windows, so two evaluations are comparable
    losses = []
    for _ in range(batches):
        x, y = get_batch(ids, model.config.block_size, BATCH_SIZE, rng)
        _, loss = model(x, y)
        losses.append(loss.item())
    model.train()
    return float(np.mean(losses))


def train(
    config: GPTConfig | None = None,
    *,
    max_steps: int = MAX_STEPS,
    checkpoint_steps: tuple[int, ...] = CHECKPOINT_STEPS,
    out_dir: Path | None = None,
    quiet: bool = False,
) -> dict:
    """Run the training loop. Returns the log that is also written to ``log.json``."""
    rng = seed_everything(SEED)
    tokenizer, train_ids, val_ids = load_corpus()
    config = config or GPTConfig(vocab_size=tokenizer.vocab_size)
    out_dir = out_dir or checkpoint_dir()
    out_dir.mkdir(parents=True, exist_ok=True)

    model = GPT(config)
    optimizer = torch.optim.AdamW(model.parameters(), lr=MAX_LR, weight_decay=0.01)
    eval_steps = set(checkpoint_steps) | set(range(0, max_steps + 1, EVAL_EVERY)) | {max_steps}
    log: dict = {
        "config": config.__dict__ | {"n_params": model.n_params()},
        "batch_size": BATCH_SIZE,
        "max_steps": max_steps,
        "train_curve": {
            "step": [],
            "loss": [],
        },  # loss of the batch just trained on, every 10 steps
        "evals": [],  # {"step", "train_loss", "val_loss"} on fixed held-out windows
        "checkpoints": [],
    }
    started = time.time()

    def evaluate_and_save(step: int) -> None:
        if step not in eval_steps:
            return
        entry = {
            "step": step,
            "train_loss": estimate_loss(model, train_ids),
            "val_loss": estimate_loss(model, val_ids),
        }
        log["evals"].append(entry)
        if step in checkpoint_steps:
            save_checkpoint(model, out_dir / f"step_{step:05d}.pt", step=step)
            log["checkpoints"].append(step)
        if not quiet:
            print(
                f"step {step:5d}  train {entry['train_loss']:.3f}  val {entry['val_loss']:.3f}  "
                f"({time.time() - started:.0f} s)"
            )

    evaluate_and_save(0)  # the untrained model: loss is close to ln(vocab_size)
    model.train()
    # region: training_loop
    for step in range(max_steps):
        for group in optimizer.param_groups:
            group["lr"] = learning_rate(step, max_steps)

        x, y = get_batch(train_ids, config.block_size, BATCH_SIZE, rng)  # (B, T) each
        _, loss = model(x, y)  # how surprised was the model by the real next characters?

        optimizer.zero_grad(set_to_none=True)
        loss.backward()  # gradient of that surprise with respect to every parameter
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()  # nudge every parameter a little downhill
        # endregion

        if step % 10 == 0:
            log["train_curve"]["step"].append(step)
            log["train_curve"]["loss"].append(loss.item())
        evaluate_and_save(step + 1)

    log["seconds"] = round(time.time() - started)
    (out_dir / "log.json").write_text(json.dumps(log), encoding="utf-8")
    return log


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--steps", type=int, default=MAX_STEPS, help="number of training steps")
    args = parser.parse_args()
    steps = (*(s for s in CHECKPOINT_STEPS if s < args.steps), args.steps)
    # A shorter run gets its own folder, so it never replaces the full run that export.py reads.
    out_dir = checkpoint_dir()
    if args.steps != MAX_STEPS:
        out_dir = out_dir / f"steps_{args.steps}"
    log = train(max_steps=args.steps, checkpoint_steps=steps, out_dir=out_dir)
    print(f"done in {log['seconds']} s; checkpoints in {out_dir}")

    # Let the model that was just trained write a few lines.
    model, _ = load_checkpoint(out_dir / f"step_{args.steps:05d}.pt")
    tokenizer, _, _ = load_corpus()
    prompt = torch.tensor([tokenizer.encode("ROMEO:\n")])
    generator = torch.Generator().manual_seed(SEED)
    written = model.generate(prompt, 200, temperature=0.8, generator=generator)
    print("\n" + tokenizer.decode(written[0].tolist()))


if __name__ == "__main__":
    main()
