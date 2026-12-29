"""Does position information matter? Train four tiny models on a task that needs word order.

The task: at every position, output the token that came just before. One
attention layer can do it, but only if it can tell which token is "the one
before me". We train the same small model four times: with no position
information, with sinusoidal encodings, with a learned table, and with RoPE.

    uv run python -m lessons.m04_transformer.l03_position.experiment

Takes about 10 seconds on a CPU.
"""

from __future__ import annotations

import math
from collections import Counter

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l03_position.position import sinusoidal_encoding

SCHEMES = ("none", "sinusoidal", "learned", "rope")
VOCAB, N_TOKENS, D_MODEL = 16, 12, 32
STEPS, BATCH, EVAL_EVERY = 600, 64, 25


def rope_torch(x: torch.Tensor) -> torch.Tensor:
    """RoPE for a batch: rotate pairs of the last dimension by position * frequency."""
    n_tokens, d = x.shape[-2], x.shape[-1]
    freq = 1.0 / 10000 ** (torch.arange(0, d, 2) / d)  # (d/2,)
    angle = torch.arange(n_tokens)[:, None] * freq  # (T, d/2)
    cos, sin = angle.cos(), angle.sin()
    even, odd = x[..., 0::2], x[..., 1::2]
    return torch.stack([even * cos - odd * sin, even * sin + odd * cos], dim=-1).flatten(-2)


# region: model
class TinyAttention(nn.Module):
    """Token embedding, one attention head, and a layer that reads out the answer."""

    def __init__(self, scheme: str, learned_scale: float = 0.02):
        super().__init__()
        self.scheme = scheme
        self.embed = nn.Embedding(VOCAB, D_MODEL)
        self.query = nn.Linear(D_MODEL, D_MODEL)
        self.key = nn.Linear(D_MODEL, D_MODEL)
        self.value = nn.Linear(D_MODEL, D_MODEL)
        self.unembed = nn.Linear(D_MODEL, VOCAB)
        if scheme == "learned":
            table = torch.randn(N_TOKENS, D_MODEL) * learned_scale
            self.positions = nn.Parameter(table)  # trained
        if scheme == "sinusoidal":
            table = torch.tensor(sinusoidal_encoding(N_TOKENS, D_MODEL), dtype=torch.float32)
            self.register_buffer("positions", table)  # fixed, never trained

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        x = self.embed(tokens)  # (B, T, d_model)
        if self.scheme in ("sinusoidal", "learned"):
            x = x + self.positions  # position is added to the input
        q, k, v = self.query(x), self.key(x), self.value(x)
        if self.scheme == "rope":
            q, k = rope_torch(q), rope_torch(k)  # position is a rotation of q and k
        scores = q @ k.transpose(-2, -1) / math.sqrt(D_MODEL)  # (B, T, T), no mask
        return self.unembed(F.softmax(scores, dim=-1) @ v)  # (B, T, vocab)


# endregion


def make_batch(generator: torch.Generator, batch: int) -> tuple[torch.Tensor, torch.Tensor]:
    """Random tokens; the target at position i is the token at position i - 1."""
    tokens = torch.randint(VOCAB, (batch, N_TOKENS), generator=generator)
    return tokens, tokens[:, :-1]  # targets for positions 1..T-1


def accuracy(model: nn.Module, tokens: torch.Tensor, targets: torch.Tensor) -> float:
    with torch.no_grad():
        predicted = model(tokens)[:, 1:].argmax(dim=-1)
    return (predicted == targets).float().mean().item()


def best_accuracy_without_order(n_sequences: int = 20_000, seed: int = 0) -> float:
    """The ceiling for any model that sees which tokens are present, but not where.

    It knows its own token, so the best it can do is to name the token that
    appears most often among the others. Simulated, not trained.
    """
    generator = torch.Generator().manual_seed(seed)
    sequences = torch.randint(VOCAB, (n_sequences, N_TOKENS), generator=generator)
    expected_hits = 0.0
    for tokens in sequences.tolist():
        for own in tokens[1:]:  # position 0 has no previous token
            others = Counter(tokens)
            others[own] -= 1
            # The previous token is equally likely to be any of the others.
            expected_hits += max(others.values()) / (N_TOKENS - 1)
    return expected_hits / (n_sequences * (N_TOKENS - 1))


def train(scheme: str, seed: int = 0, steps: int = STEPS, learned_scale: float = 0.02) -> dict:
    """Train one model; return its accuracy on fresh sequences as training goes on."""
    seed_everything(seed)
    generator = torch.Generator().manual_seed(seed)
    test_tokens, test_targets = make_batch(torch.Generator().manual_seed(seed + 1), 512)
    model = TinyAttention(scheme, learned_scale)
    optimizer = torch.optim.Adam(model.parameters(), lr=3e-3)

    curve_steps, curve_accuracy = [0], [accuracy(model, test_tokens, test_targets)]
    for step in range(1, steps + 1):
        tokens, targets = make_batch(generator, BATCH)
        logits = model(tokens)[:, 1:]  # (B, T-1, vocab): position 0 has no previous token
        loss = F.cross_entropy(logits.reshape(-1, VOCAB), targets.reshape(-1))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if step % EVAL_EVERY == 0:
            curve_steps.append(step)
            curve_accuracy.append(accuracy(model, test_tokens, test_targets))
    return {"scheme": scheme, "steps": curve_steps, "accuracy": curve_accuracy}


def run(steps: int = STEPS) -> list[dict]:
    return [train(scheme, steps=steps) for scheme in SCHEMES]


def main() -> None:
    print(f"Task: output the previous token. {N_TOKENS} tokens, vocabulary of {VOCAB}.")
    for result in run():
        print(
            f"  {result['scheme']:<11} accuracy after {STEPS} steps: {result['accuracy'][-1]:.1%}"
        )
    print(f"  best possible without order: {best_accuracy_without_order():.1%}")


if __name__ == "__main__":
    main()
