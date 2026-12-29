"""Pretraining: the anatomy of the loop that turns text into a language model.

Data, the next-token objective, scale and compute. The whole recipe is here, in the order the
lesson explains it: turn text into token ids, cut random windows out of it, ask the model for the
next token at every position, measure how surprised it was, and nudge the parameters.

Run the demo from the repository root (downloads the 1.1 MB Tiny Shakespeare corpus once, then
trains for 300 steps, about 20 seconds on 4 CPU cores):

    uv run python -m lessons.m05_llms.l01_pretraining.pretraining
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.data import tiny_shakespeare
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l01_pretraining.gpt import GPT, GPTConfig


# region: tokenizer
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


# endregion


def split_data(ids: Sequence[int], val_fraction: float = 0.1) -> tuple[torch.Tensor, torch.Tensor]:
    """The first 90% of the text trains the model; the last 10% is never trained on."""
    data = torch.tensor(ids, dtype=torch.long)
    n_train = int(len(data) * (1 - val_fraction))
    return data[:n_train], data[n_train:]


# region: batch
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


# endregion


# region: objective
def next_token_loss(logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Cross-entropy between the predicted distributions and the tokens that really came next.

    ``logits`` is ``(batch, time, vocab_size)`` and ``targets`` is ``(batch, time)``. The loss is
    the average over every position of ``-log p(true next token)``, in nats: 0 means certain and
    right, ``log(vocab_size)`` is what guessing uniformly costs.
    """
    vocab_size = logits.size(-1)
    return F.cross_entropy(logits.view(-1, vocab_size), targets.view(-1))


# endregion


# region: schedule
def lr_at(step: int, *, max_lr: float, warmup_steps: int, max_steps: int) -> float:
    """Learning rate for one step: a linear warmup, then a cosine decay to a tenth of the peak."""
    if step < warmup_steps:
        return max_lr * (step + 1) / warmup_steps
    progress = (step - warmup_steps) / max(1, max_steps - warmup_steps)  # 0 to 1
    min_lr = 0.1 * max_lr
    return min_lr + 0.5 * (max_lr - min_lr) * (1 + math.cos(math.pi * min(1.0, progress)))


# endregion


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


# region: step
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


# endregion


# region: loop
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


# endregion


# --------------------------------------------------------------- baselines without a network


def uniform_loss(vocab_size: int) -> float:
    """Loss of a model that gives every token the same probability: ``log(vocab_size)``."""
    return math.log(vocab_size)


def unigram_loss(train_ids: Sequence[int], val_ids: Sequence[int], vocab_size: int) -> float:
    """Loss of a model that ignores the context and predicts how often each token occurs."""
    counts = np.bincount(np.asarray(train_ids), minlength=vocab_size) + 1.0  # add-one smoothing
    probs = counts / counts.sum()
    return float(-np.log(probs[np.asarray(val_ids)]).mean())


def bigram_loss(train_ids: Sequence[int], val_ids: Sequence[int], vocab_size: int) -> float:
    """Loss of a model that looks at one previous token: a table of "what follows what"."""
    train, val = np.asarray(train_ids), np.asarray(val_ids)
    counts = np.ones((vocab_size, vocab_size))  # add-one smoothing
    np.add.at(counts, (train[:-1], train[1:]), 1.0)
    probs = counts / counts.sum(axis=1, keepdims=True)  # row a: P(next = b | current = a)
    return float(-np.log(probs[val[:-1], val[1:]]).mean())


# ------------------------------------------------------------------------------------- demo


@torch.no_grad()
def sample_text(
    model: GPT,
    tokenizer: CharTokenizer,
    prompt: str,
    n_chars: int,
    *,
    temperature: float = 0.8,
    seed: int = 0,
) -> str:
    """Continue ``prompt`` for ``n_chars`` characters. The same seed gives the same dice rolls."""
    generator = torch.Generator().manual_seed(seed)
    model.eval()
    idx = torch.tensor([tokenizer.encode(prompt)], dtype=torch.long)
    out = model.generate(idx, n_chars, temperature=temperature, generator=generator)
    model.train()
    return tokenizer.decode(out[0].tolist())


def main() -> None:
    seed_everything(0)
    text = tiny_shakespeare()
    tokenizer = CharTokenizer(text)
    ids = tokenizer.encode(text)
    train_data, val_data = split_data(ids)
    print(f"corpus: {len(text):,} characters, {tokenizer.vocab_size} distinct")

    x, y = get_batch(train_data, 10, 1, torch.Generator().manual_seed(0))
    print(f"one window: x = {tokenizer.decode(x[0].tolist())!r}")
    print(f"            y = {tokenizer.decode(y[0].tolist())!r}  (x moved one character)")

    n_train = len(train_data)
    print("\nloss of models with no network, in nats per character:")
    print(f"  uniform guess        {uniform_loss(tokenizer.vocab_size):.3f}")
    print(
        f"  letter frequencies   {unigram_loss(ids[:n_train], ids[n_train:], tokenizer.vocab_size):.3f}"
    )
    print(
        f"  previous character   {bigram_loss(ids[:n_train], ids[n_train:], tokenizer.vocab_size):.3f}"
    )

    model = GPT(GPTConfig(vocab_size=tokenizer.vocab_size))
    config = TrainConfig(max_steps=300, warmup_steps=30, eval_every=100)
    print(f"\ntraining a GPT with {model.n_params():,} parameters for {config.max_steps} steps:")
    history = train(model, train_data, val_data, config)
    for step, train_loss, val_loss in zip(
        history["eval_steps"], history["eval_train"], history["eval_val"]
    ):
        print(f"  step {step:4d}   train loss {train_loss:.3f}   val loss {val_loss:.3f}")
    print("\nsample after 300 steps:")
    print(sample_text(model, tokenizer, "ROMEO:", 160))


if __name__ == "__main__":
    main()
