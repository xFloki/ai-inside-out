"""The pretraining loop of `m05_llms/l01_pretraining`, copied so this lesson stands on its own.

Cut random windows of text, predict every next character, measure the loss, nudge the
parameters. Every experiment of this lesson trains with these functions.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn.functional as F

from lessons.m05_llms.l02_scaling.gpt import GPT


class CharTokenizer:
    """One token per character. The vocabulary is every distinct character of the text."""

    def __init__(self, text: str) -> None:
        self.chars = sorted(set(text))
        self.stoi = {ch: i for i, ch in enumerate(self.chars)}

    @property
    def vocab_size(self) -> int:
        return len(self.chars)

    def encode(self, text: str) -> list[int]:
        return [self.stoi[ch] for ch in text]

    def decode(self, ids: Sequence[int]) -> str:
        return "".join(self.chars[int(i)] for i in ids)


def split_data(ids: Sequence[int], val_fraction: float = 0.1) -> tuple[torch.Tensor, torch.Tensor]:
    """The first 90% of the text trains the model; the last 10% is never trained on."""
    data = torch.tensor(ids, dtype=torch.long)
    n_train = int(len(data) * (1 - val_fraction))
    return data[:n_train], data[n_train:]


def get_batch(
    data: torch.Tensor, block_size: int, batch_size: int, generator: torch.Generator
) -> tuple[torch.Tensor, torch.Tensor]:
    """Cut ``batch_size`` random windows out of the text.

    ``x`` is a window of ``block_size`` tokens. ``y`` is the same window moved one token to the
    right, so ``y[:, t]`` is the token that follows ``x[:, : t + 1]``: every window holds
    ``block_size`` prediction problems, and the text itself is the answer key.
    """
    starts = torch.randint(len(data) - block_size, (batch_size,), generator=generator)
    x = torch.stack([data[s : s + block_size] for s in starts])  # (batch, time)
    y = torch.stack([data[s + 1 : s + block_size + 1] for s in starts])  # (batch, time)
    return x, y


def next_token_loss(logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Cross-entropy between the predicted distributions and the tokens that really came next.

    ``logits`` is ``(batch, time, vocab_size)`` and ``targets`` is ``(batch, time)``. The loss is
    the average over every position of ``-log p(true next token)``, in nats: 0 means certain and
    right, ``log(vocab_size)`` is what guessing uniformly costs.
    """
    vocab_size = logits.size(-1)
    return F.cross_entropy(logits.view(-1, vocab_size), targets.view(-1))


def lr_at(step: int, *, max_lr: float, warmup_steps: int, max_steps: int) -> float:
    """Learning rate for one step: a linear warmup, then a cosine decay to a tenth of the peak."""
    if step < warmup_steps:
        return max_lr * (step + 1) / warmup_steps
    progress = (step - warmup_steps) / max(1, max_steps - warmup_steps)  # 0 to 1
    min_lr = 0.1 * max_lr
    return min_lr + 0.5 * (max_lr - min_lr) * (1 + math.cos(math.pi * min(1.0, progress)))


@torch.no_grad()
def estimate_loss(
    model: GPT, data: torch.Tensor, *, batch_size: int = 32, n_batches: int = 16, seed: int = 0
) -> float:
    """Average loss over the same ``n_batches`` random windows every time it is called.

    One batch is a noisy measurement. Fixing the windows makes two checkpoints comparable.
    """
    generator = torch.Generator().manual_seed(seed)
    model.eval()
    losses = []
    for _ in range(n_batches):
        x, y = get_batch(data, model.config.block_size, batch_size, generator)
        losses.append(next_token_loss(model(x), y).item())
    model.train()
    return float(np.mean(losses))


@dataclass(frozen=True)
class TrainConfig:
    max_steps: int = 3000
    batch_size: int = 32
    max_lr: float = 3e-3
    warmup_steps: int = 100
    weight_decay: float = 0.1
    grad_clip: float = 1.0
    log_every: int = 10  # record the batch loss this often
    eval_every: int = 50  # measure the loss on fixed train and val windows this often
    seed: int = 0


def train_step(
    model: GPT,
    optimizer: torch.optim.Optimizer,
    x: torch.Tensor,
    y: torch.Tensor,
    *,
    lr: float,
    grad_clip: float = 1.0,
) -> float:
    """One update. A pretraining run is these lines, repeated."""
    for group in optimizer.param_groups:
        group["lr"] = lr
    loss = next_token_loss(model(x), y)  # predict every next token, measure the surprise
    optimizer.zero_grad()
    loss.backward()  # for every parameter: which way lowers the loss?
    torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)  # no giant steps
    optimizer.step()  # move every parameter a little that way
    return loss.item()


def train(
    model: GPT,
    train_data: torch.Tensor,
    val_data: torch.Tensor,
    config: TrainConfig,
    *,
    checkpoints: Sequence[int] = (),
    on_checkpoint: Callable[[int, GPT], None] | None = None,
) -> dict[str, list[float]]:
    """Train ``model`` in place and return the curves. "Step k" means: after k updates."""
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=config.max_lr, weight_decay=config.weight_decay
    )
    generator = torch.Generator().manual_seed(config.seed)
    keys = ("steps", "train_loss", "lr", "eval_steps", "eval_train", "eval_val")
    history: dict[str, list[float]] = {key: [] for key in keys}
    schedule = {"max_lr": config.max_lr, "warmup_steps": config.warmup_steps}
    for step in range(config.max_steps + 1):
        if step % config.eval_every == 0 or step in checkpoints:
            history["eval_steps"].append(step)
            history["eval_train"].append(estimate_loss(model, train_data))
            history["eval_val"].append(estimate_loss(model, val_data))
        if on_checkpoint is not None and step in checkpoints:
            on_checkpoint(step, model)
        if step == config.max_steps:
            break

        x, y = get_batch(train_data, model.config.block_size, config.batch_size, generator)
        lr = lr_at(step, max_steps=config.max_steps, **schedule)
        loss = train_step(model, optimizer, x, y, lr=lr, grad_clip=config.grad_clip)
        if step % config.log_every == 0:
            history["steps"].append(step)
            history["train_loss"].append(loss)
            history["lr"].append(lr)
    return history
