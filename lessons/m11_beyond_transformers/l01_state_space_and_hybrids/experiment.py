"""What does selectivity buy? Two tiny models play "which key do I hold?".

A stream of events from a dungeon game goes by. Most are noise (steps, coins, chat). Now and then
the player picks up a key, which replaces the one they had. After every event the model must say
the color of the key in hand. The model has one state-space layer and no other memory.

    uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.experiment
"""

from __future__ import annotations

from math import isnan

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l01_state_space_and_hybrids.ssm import StateSpaceLayer

KEYS = ("red key", "blue key", "green key", "silver key")
NOISE = ("step", "jump", "coin", "chat", "rest", "map")
EVENTS = KEYS + NOISE
D_MODEL, N_STATE = 16, 4
N_EVENTS, KEY_RATE = 64, 0.08
STEPS, BATCH, LEARNING_RATE = 600, 64, 1e-2


# region: task
def dungeon(batch: int, generator: torch.Generator) -> tuple[torch.Tensor, torch.Tensor]:
    """Random event streams, and the key in hand after every event. Both (B, T)."""
    noise = torch.randint(len(KEYS), len(EVENTS), (batch, N_EVENTS), generator=generator)
    keys = torch.randint(len(KEYS), (batch, N_EVENTS), generator=generator)
    is_key = torch.rand(batch, N_EVENTS, generator=generator) < KEY_RATE
    is_key[:, 0] = True  # the player always starts with a key
    events = torch.where(is_key, keys, noise)
    last = torch.where(is_key, torch.arange(N_EVENTS), 0).cummax(dim=1).values
    return events, events.gather(1, last)


# endregion


class KeyTracker(nn.Module):
    def __init__(self, selective: bool, d_model: int = D_MODEL):
        super().__init__()
        self.embed = nn.Embedding(len(EVENTS), d_model)
        self.memory = StateSpaceLayer(d_model, N_STATE, selective)
        self.answer = nn.Linear(d_model, len(KEYS))

    def forward(self, events: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        remembered, keep = self.memory(self.embed(events))
        return self.answer(remembered), keep


def train(selective: bool, steps: int = STEPS, d_model: int = D_MODEL, seed: int = 0) -> KeyTracker:
    seed_everything(seed)
    data = torch.Generator().manual_seed(1)
    model = KeyTracker(selective, d_model)
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    for _ in range(steps):
        events, target = dungeon(BATCH, data)
        logits, _ = model(events)
        loss = F.cross_entropy(logits.flatten(0, 1), target.flatten())
        optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
    return model.eval()


def events_since_key(events: torch.Tensor) -> torch.Tensor:
    """0 on the event that brings a key, 1 on the next event, and so on."""
    now = torch.arange(events.shape[1])
    return now - torch.where(events < len(KEYS), now, 0).cummax(dim=1).values


@torch.no_grad()
def evaluate(model: KeyTracker, n: int = 4000) -> dict:
    """Accuracy, and how sure the model is of the right key as time passes."""
    events, target = dungeon(n, torch.Generator().manual_seed(2))
    logits, _ = model(events)
    right = logits.softmax(-1).gather(-1, target[..., None])[..., 0]
    correct = (logits.argmax(-1) == target).float()
    age = events_since_key(events)
    buckets = [age == a for a in range(41)]
    return {
        "accuracy": correct.mean().item(),
        "accuracy_by_age": [correct[b].mean().item() for b in buckets],
        "sure_by_age": [right[b].mean().item() for b in buckets],
    }


def main() -> None:
    for selective in (False, True):
        model = train(selective)
        result = evaluate(model)
        n_params = sum(p.numel() for p in model.parameters())
        name = "selective" if selective else "plain"
        by_age = result["accuracy_by_age"]
        # With frequent keys nobody waits 40 events, and an empty bucket is nan.
        ages = " ".join("-" if isnan(by_age[a]) else f"{by_age[a]:.0%}" for a in (0, 5, 10, 20, 40))
        print(f"{name:10s} {n_params:4d} parameters  accuracy {result['accuracy']:.1%}")
        print(f"           0, 5, 10, 20 and 40 events after the key: {ages}")


if __name__ == "__main__":
    main()
