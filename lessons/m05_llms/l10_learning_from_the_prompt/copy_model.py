"""A tiny attention-only model that learns to continue a pattern it has never seen.

    uv run python -m lessons.m05_llms.l10_learning_from_the_prompt.copy_model

Every training sequence is a new random string that repeats: ``k7q2 k7q2 k7q2 …``. The string
and its length change every time, so there is nothing about them to store in the weights. The
only way to predict the next letter is to find the last time this letter appeared and to copy
what came after it. Two attention layers learn that. One layer cannot.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import torch
from torch import nn
from torch.nn import functional as F

from lessons.common.seeds import seed_everything

ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
N_VOCAB = len(ALPHABET)
N_TIME = 48
MIN_PERIOD, MAX_PERIOD = 6, 20
D_MODEL = 64
N_TEST = 256


# region: data
def repeated_strings(batch: int, rng: torch.Generator) -> tuple[torch.Tensor, torch.Tensor]:
    """Random strings, each repeated until the row is full. Returns the ids and the periods."""
    period = torch.randint(MIN_PERIOD, MAX_PERIOD + 1, (batch,), generator=rng)
    letters = torch.randint(0, N_VOCAB, (batch, N_TIME), generator=rng)
    position = torch.arange(N_TIME) % period[:, None]  # 0 1 2 … p-1 0 1 2 …
    return letters.gather(1, position), period


# endregion


class AttentionLayer(nn.Module):
    """One head of causal self-attention, added to the stream. No MLP."""

    def __init__(self, d_model: int = D_MODEL) -> None:
        super().__init__()
        self.norm = nn.LayerNorm(d_model)
        self.query = nn.Linear(d_model, d_model, bias=False)
        self.key = nn.Linear(d_model, d_model, bias=False)
        self.value = nn.Linear(d_model, d_model, bias=False)
        self.output = nn.Linear(d_model, d_model, bias=False)

    def forward(self, stream: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x = self.norm(stream)  # (batch, time, d_model)
        scores = self.query(x) @ self.key(x).transpose(1, 2) / math.sqrt(x.shape[-1])
        future = torch.ones(x.shape[1], x.shape[1], dtype=torch.bool).triu(1)
        weights = scores.masked_fill(future, -torch.inf).softmax(-1)  # (batch, time, time)
        return self.output(weights @ self.value(x)), weights


class CopyModel(nn.Module):
    """Embeddings, one or two attention layers, and a score per letter."""

    def __init__(self, n_layer: int) -> None:
        super().__init__()
        self.token = nn.Embedding(N_VOCAB, D_MODEL)
        self.position = nn.Embedding(N_TIME, D_MODEL)
        self.layers = nn.ModuleList([AttentionLayer() for _ in range(n_layer)])
        self.norm = nn.LayerNorm(D_MODEL)
        self.unembed = nn.Linear(D_MODEL, N_VOCAB, bias=False)

    def forward(
        self, ids: torch.Tensor, switched_off: int | None = None
    ) -> tuple[torch.Tensor, list[torch.Tensor]]:
        stream = self.token(ids) + self.position(torch.arange(ids.shape[1]))
        attention = []
        for i, layer in enumerate(self.layers):
            change, weights = layer(stream)
            attention.append(weights)
            if i != switched_off:
                stream = stream + change
        return self.unembed(self.norm(stream)), attention


@dataclass
class Scores:
    first_loss: float  # letters nobody could predict: the string has not repeated yet
    repeat_loss: float  # letters that a copy of the string gives away
    repeat_accuracy: float


@torch.no_grad()
def evaluate(
    model: CopyModel, ids: torch.Tensor, period: torch.Tensor, switched_off: int | None = None
) -> Scores:
    logits, _ = model(ids, switched_off)
    logits, target = logits[:, :-1], ids[:, 1:]
    loss = F.cross_entropy(logits.transpose(1, 2), target, reduction="none")
    right = logits.argmax(-1) == target
    place = torch.arange(1, N_TIME)  # the place of the letter to predict
    first = place < period[:, None]
    # One letter into the second copy is the first place where looking back can help.
    repeat = place > period[:, None]
    return Scores(
        loss[first].mean().item(), loss[repeat].mean().item(), right[repeat].float().mean().item()
    )


# region: scores
def looks_one_back(weights: torch.Tensor) -> float:
    """Share of attention on the letter just before (first layer: "what came before me?")."""
    return weights.diagonal(-1, 1, 2).mean().item()


def looks_after_last_time(weights: torch.Tensor, period: torch.Tensor) -> float:
    """Share of attention on the letters that followed earlier copies of the current one."""
    shares = []
    for row, p in zip(weights, period.tolist(), strict=True):
        for now in range(p, N_TIME):
            followers = torch.arange(now - p + 1, 0, -p)
            shares.append(row[now, followers].sum())
    return torch.stack(shares).mean().item()


# endregion


def test_strings() -> tuple[torch.Tensor, torch.Tensor]:
    """The strings that score a model. Never used for training."""
    return repeated_strings(N_TEST, torch.Generator().manual_seed(9))


def train(n_layer: int, steps: int, *, seed: int = 0, on_step=None) -> CopyModel:
    """Train on fresh strings. ``on_step(step, model)`` runs before each update and at the end."""
    seed_everything(seed)
    rng = torch.Generator().manual_seed(seed + 100)
    model = CopyModel(n_layer)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    for step in range(steps + 1):
        if on_step:
            on_step(step, model)
        if step == steps:
            break
        ids, _ = repeated_strings(64, rng)
        logits, _ = model(ids)
        loss = F.cross_entropy(logits[:, :-1].reshape(-1, N_VOCAB), ids[:, 1:].reshape(-1))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return model


def to_ids(text: str) -> torch.Tensor:
    return torch.tensor([ALPHABET.index(c) for c in text])


def main() -> None:
    ids, period = test_strings()
    print(f"guessing blindly: loss {math.log(N_VOCAB):.2f}, right {1 / N_VOCAB:.0%}")
    for n_layer in (1, 2):
        model = train(n_layer, 1000)
        s = evaluate(model, ids, period)
        print(
            f"{n_layer} layer(s): first copy {s.first_loss:.2f}, "
            f"later copies {s.repeat_loss:.2f} ({s.repeat_accuracy:.0%} right)"
        )
    for i in (0, 1):
        s = evaluate(model, ids, period, switched_off=i)
        print(f"  without layer {i + 1}: {s.repeat_accuracy:.0%} right")


if __name__ == "__main__":
    main()
