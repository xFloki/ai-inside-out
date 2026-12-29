"""Step 4: train the model and keep a log.

    uv run python -m lessons.m13_capstones.c03_train_your_own_llm.train
    uv run python -m lessons.m13_capstones.c03_train_your_own_llm.train --steps 300   # a quick look

Checkpoints, the tokenizer and the log land in ``.cache/m13_capstones/c03_train_your_own_llm/``.
A short run gets a folder of its own, so it never replaces the full one.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.data import cache_dir
from lessons.common.seeds import make_rng, seed_everything
from lessons.m13_capstones.c03_train_your_own_llm.data import load_corpus
from lessons.m13_capstones.c03_train_your_own_llm.model import (
    GPT,
    GPTConfig,
    n_params,
    save_checkpoint,
)
from lessons.m13_capstones.c03_train_your_own_llm.tokenizer import (
    VOCAB_SIZE,
    Tokenizer,
    train_bpe,
)

LESSON = "m13_capstones/c03_train_your_own_llm"
SEED = 0
MAX_STEPS = 12_000
BATCH_SIZE = 16
MAX_LR = 2e-3
MIN_LR = 1e-4
WARMUP_STEPS = 200
CHECKPOINT_STEPS = (0, 100, 300, 1000, 3000, 12_000)
EVAL_EVERY = 250
EVAL_BATCHES = 40


def run_dir(steps: int = MAX_STEPS) -> Path:
    path = cache_dir() / LESSON
    if steps != MAX_STEPS:
        path = path / f"steps_{steps}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def learning_rate(step: int, max_steps: int) -> float:
    """Warm up in a straight line, then follow a cosine down to MIN_LR."""
    if step < WARMUP_STEPS:
        return MAX_LR * (step + 1) / WARMUP_STEPS
    progress = (step - WARMUP_STEPS) / max(1, max_steps - WARMUP_STEPS)
    return MIN_LR + 0.5 * (MAX_LR - MIN_LR) * (1 + math.cos(math.pi * progress))


# region: batches
def pack(stories: list[str], tokenizer: Tokenizer) -> np.ndarray:
    """All stories in one long row of token ids, each followed by the end-of-story token."""
    ids: list[int] = []
    for story in stories:
        ids += tokenizer.encode(story)
        ids.append(0)  # END_OF_STORY: how the model learns to stop
    return np.array(ids, dtype=np.int64)


def get_batch(ids: np.ndarray, block_size: int, batch_size: int, rng: np.random.Generator):
    """Random windows. The target of every position is the token one place to the right."""
    starts = rng.integers(0, len(ids) - block_size, size=batch_size)
    windows = np.stack([ids[s : s + block_size + 1] for s in starts])
    x, y = windows[:, :-1], windows[:, 1:]
    return torch.from_numpy(x), torch.from_numpy(y)


# endregion


def cross_entropy(model: GPT, x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    return F.cross_entropy(model(x).flatten(0, 1), y.flatten())


@torch.no_grad()
def estimate_loss(model: GPT, ids: np.ndarray, batches: int = EVAL_BATCHES) -> float:
    """Mean loss on the same random windows every time, so two evaluations are comparable."""
    rng = make_rng(1234)
    block = model.config.block_size
    batch_losses = [
        cross_entropy(model, *get_batch(ids, block, BATCH_SIZE, rng)).item() for _ in range(batches)
    ]
    return float(np.mean(batch_losses))


def train(
    config: GPTConfig,
    train_ids: np.ndarray,
    val_ids: np.ndarray,
    out_dir: Path,
    *,
    max_steps: int = MAX_STEPS,
    checkpoint_steps: tuple[int, ...] = CHECKPOINT_STEPS,
) -> dict:
    rng = seed_everything(SEED)
    model = GPT(config)
    optimizer = torch.optim.AdamW(model.parameters(), lr=MAX_LR, weight_decay=0.05)
    log: dict = {
        "config": vars(config) | {"n_params": n_params(model)},
        "train_tokens": len(train_ids),
        "val_tokens": len(val_ids),
        "batch_size": BATCH_SIZE,
        "max_steps": max_steps,
        "evals": [],
        "checkpoints": [],
    }
    started = time.time()

    # region: loop
    for step in range(max_steps + 1):
        if step % EVAL_EVERY == 0 or step in checkpoint_steps or step == max_steps:
            entry = {
                "step": step,
                "train_loss": estimate_loss(model, train_ids),
                "val_loss": estimate_loss(model, val_ids),
            }
            log["evals"].append(entry)
            print(entry, f"{time.time() - started:.0f} s", flush=True)
        if step in checkpoint_steps:
            save_checkpoint(model, out_dir / f"step_{step:05d}.pt")
            log["checkpoints"].append(step)
        if step == max_steps:
            break

        for group in optimizer.param_groups:
            group["lr"] = learning_rate(step, max_steps)
        loss = cross_entropy(model, *get_batch(train_ids, config.block_size, BATCH_SIZE, rng))
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
    # endregion

    log["seconds"] = round(time.time() - started)
    (out_dir / "log.json").write_text(json.dumps(log), encoding="utf-8")
    return log


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--steps", type=int, default=MAX_STEPS)
    steps = parser.parse_args().steps
    out_dir = run_dir(steps)

    corpus = load_corpus()
    tokenizer = Tokenizer(*train_bpe(corpus.train, VOCAB_SIZE))
    tokenizer.save(out_dir / "tokenizer.json")
    train_ids, val_ids = pack(corpus.train, tokenizer), pack(corpus.val, tokenizer)
    print(f"{len(train_ids):,} training tokens, {len(val_ids):,} validation tokens")

    config = GPTConfig(vocab_size=len(tokenizer.vocab))
    checkpoints = (*(s for s in CHECKPOINT_STEPS if s < steps), steps)
    log = train(config, train_ids, val_ids, out_dir, max_steps=steps, checkpoint_steps=checkpoints)
    print(f"done in {log['seconds']} s; files in {out_dir}")


if __name__ == "__main__":
    main()
