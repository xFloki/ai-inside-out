"""Train the shell-game model.

    uv run python -m lessons.m05_llms.l06_reasoning.train

One model learns all six thinking budgets at once: every training example starts
with a budget token that says how many positions to write before the answer.
Three sizes are trained (1, 2 and 3 blocks) so the lesson can show what depth
buys. About 8 minutes in total on 4 CPU cores; checkpoints go to ``.cache/l06_reasoning/``.
"""

from __future__ import annotations

import time
from pathlib import Path

import torch
import torch.nn.functional as F

from lessons.common.data import cache_dir
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l06_reasoning.model import TinyGPT
from lessons.m05_llms.l06_reasoning.shell_game import (
    BLOCK_SIZE,
    PAD,
    PROMPT_LENGTH,
    VOCAB_SIZE,
    training_batch,
)

SEED = 0
STEPS = 3_000
BATCH_SIZE = 256
LR = 1e-3


DEPTHS = [1, 2, 3]  # number of blocks; the lesson's main model is the deepest


def checkpoint_path(n_layer: int) -> Path:
    folder = cache_dir() / "l06_reasoning"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"model_{n_layer}_blocks.pt"


def new_model(n_layer: int) -> TinyGPT:
    return TinyGPT(VOCAB_SIZE, BLOCK_SIZE, n_layer=n_layer)


# region: loss
def loss_on_batch(model: TinyGPT, batch: torch.Tensor) -> torch.Tensor:
    """Next-token loss, counted only on what the model writes: thoughts and answer."""
    logits = model(batch[:, :-1])  # (batch, time, vocab)
    targets = batch[:, 1:].clone()
    targets[:, : PROMPT_LENGTH - 1] = PAD  # the question is given, not predicted
    return F.cross_entropy(logits.reshape(-1, VOCAB_SIZE), targets.reshape(-1), ignore_index=PAD)


# endregion


def train(
    n_layer: int = 3, steps: int = STEPS, *, seed: int = SEED, log_every: int = 500
) -> TinyGPT:
    rng = seed_everything(seed)
    model = new_model(n_layer)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, max_lr=LR, total_steps=steps)
    started = time.time()
    for step in range(1, steps + 1):
        batch = torch.from_numpy(training_batch(rng, BATCH_SIZE))
        loss = loss_on_batch(model, batch)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()
        if log_every and (step % log_every == 0 or step == 1):
            print(f"step {step:6d}  loss {loss.item():.4f}  {time.time() - started:5.0f} s")
    return model.eval()


def load_or_train(n_layer: int = 3) -> TinyGPT:
    """The trained model, from ``.cache/`` if it is there, trained now if not."""
    path = checkpoint_path(n_layer)
    if path.exists():
        model = new_model(n_layer)
        model.load_state_dict(torch.load(path))
        return model.eval()
    print(f"training the {n_layer}-block model ({STEPS} steps)")
    model = train(n_layer)
    torch.save(model.state_dict(), path)
    return model


def main() -> None:
    for n_layer in DEPTHS:
        model = load_or_train(n_layer)
        print(f"{n_layer} blocks: {model.n_params():,} parameters, {checkpoint_path(n_layer)}")


if __name__ == "__main__":
    main()
