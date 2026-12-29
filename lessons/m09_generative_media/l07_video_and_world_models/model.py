"""A world model: a small network that predicts the next frame from the last two and an action.

uv run python -m lessons.m09_generative_media.l07_video_and_world_models.model
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l07_video_and_world_models.world import SIZE, play, show

PIXELS = SIZE * SIZE
HIDDEN = 192


# region: model
class WorldModel(nn.Module):
    """Two frames and an action in, 256 pixel logits out. No rules of the game anywhere."""

    def __init__(self, n_frames: int = 2):
        super().__init__()
        self.n_frames = n_frames
        self.layers = nn.Sequential(
            nn.Linear(2 * PIXELS + 3, HIDDEN),
            nn.ReLU(),
            nn.Linear(HIDDEN, HIDDEN),
            nn.ReLU(),
            nn.Linear(HIDDEN, PIXELS),
        )

    def forward(self, before: torch.Tensor, now: torch.Tensor, action: torch.Tensor):
        if self.n_frames == 1:
            before = torch.zeros_like(before)  # this model has no memory
        pressed = F.one_hot(action + 1, 3).float()  # left, stay, right
        return self.layers(torch.cat([before, now, pressed], dim=-1))


# endregion


Games = tuple[torch.Tensor, torch.Tensor]  # frames (game, time, pixels), actions (game, time)


def record_games(n_games: int, steps: int, rng: np.random.Generator) -> Games:
    games = [play(steps, rng) for _ in range(n_games)]
    frames = torch.tensor(np.stack([frames for frames, _ in games])).flatten(2)
    return frames, torch.tensor(np.stack([actions for _, actions in games]))


# region: train
def train(model: WorldModel, games: Games, steps: int, lr: float = 2e-3) -> list[float]:
    """Watch recorded games and learn to predict what comes next."""
    frames, actions = games
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps)
    losses = []
    for _ in range(steps):
        game = torch.randint(len(frames), (256,))
        t = torch.randint(1, actions.shape[1], (256,))
        logits = model(frames[game, t - 1], frames[game, t], actions[game, t])
        loss = F.binary_cross_entropy_with_logits(logits, frames[game, t + 1])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()
        losses.append(loss.item())
    return losses


# endregion


# region: dream
@torch.no_grad()
def dream(
    model: WorldModel,
    before: torch.Tensor,
    now: torch.Tensor,
    actions: torch.Tensor,
    rounded: bool = False,
) -> torch.Tensor:
    """Predict many frames in a row. After the start, the model only sees its own output."""
    frames = []
    for action in actions.unbind(-1):
        before, now = now, model(before, now, action).sigmoid()
        if rounded:
            now = (now > 0.5).float()  # clean pixels, no blur to pass on
        frames.append(now)
    return torch.stack(frames, dim=-2)  # (..., time, pixels)


# endregion


@torch.no_grad()
def still_correct(model: WorldModel, games: Games, rounded: bool = False) -> np.ndarray:
    """For every step into the dream: the share of games whose frame is right in all pixels."""
    frames, actions = games
    dreams = dream(model, frames[:, 0], frames[:, 1], actions[:, 1:], rounded)
    right = ((dreams > 0.5) == (frames[:, 2:] > 0.5)).all(-1)
    return right.float().mean(0).numpy()


@torch.no_grad()
def one_step_accuracy(model: WorldModel, games: Games) -> np.ndarray:
    """Like ``still_correct``, but the model sees two real frames before every prediction."""
    frames, actions = games
    predicted = model(frames[:, :-2], frames[:, 1:-1], actions[:, 1:]) > 0  # logit 0 is 50%
    return (predicted == (frames[:, 2:] > 0.5)).all(-1).float().mean(0).numpy()


def main() -> None:
    rng = seed_everything(0)
    model = WorldModel()
    losses = train(model, record_games(1000, 100, rng), steps=4000)
    print(f"loss: {losses[0]:.3f} -> {losses[-1]:.4f}")
    frames, actions = record_games(200, 21, rng)
    right = still_correct(model, (frames, actions))
    for steps in (1, 5, 20):
        print(
            f"{steps:2d} steps into the dream: {right[steps - 1]:.0%} of frames still exactly right"
        )
    imagined = dream(model, frames[0, 0], frames[0, 1], actions[0, 1:4])
    print("three steps ahead, dreamed:")
    print(show(imagined[-1].reshape(SIZE, SIZE).numpy()))


if __name__ == "__main__":
    main()
