"""Train the denoisers the page runs: one per shape and noise schedule (six in all).

    uv run python -m lessons.m09_generative_media.l03_diffusion.train

Each network trains for 20,000 steps, about 30 seconds on one CPU core, 3 minutes in total.
The checkpoint goes to .cache/m09_l03_diffusion/checkpoint.pt and ``export.py`` turns it
into the files the page reads.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from lessons.common.data import cache_dir
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l03_diffusion.diffusion import (
    SHAPES,
    Denoiser,
    alpha_bars,
    cosine_betas,
    linear_betas,
    shape_points,
    train,
)

SEED = 0
TRAIN_STEPS = 20_000
N_DATA = 4000
SCHEDULES = {"linear": linear_betas, "cosine": cosine_betas}


def checkpoint_path() -> Path:
    return cache_dir() / "m09_l03_diffusion" / "checkpoint.pt"


def train_one(shape: str, schedule: str, steps: int = TRAIN_STEPS) -> dict:
    """Train one denoiser from the lesson's seed. Returns its weights and its loss curve."""
    rng = seed_everything(SEED)
    data = shape_points(shape, N_DATA, rng)
    alpha_bar = alpha_bars(SCHEDULES[schedule]())
    model = Denoiser()
    losses = train(model, data, alpha_bar, steps=steps, rng=rng)
    return {"state": model.state_dict(), "losses": losses}


def train_all(steps: int = TRAIN_STEPS, log: bool = True) -> dict:
    checkpoint = {}
    for shape in SHAPES:
        for schedule in SCHEDULES:
            result = train_one(shape, schedule, steps)
            checkpoint[f"{shape}_{schedule}"] = result
            if log:
                first, last = np.mean(result["losses"][:100]), np.mean(result["losses"][-500:])
                print(f"  {shape:>8} {schedule:>6}: loss {first:.3f} -> {last:.3f}")
    return checkpoint


def load_model(checkpoint: dict, shape: str, schedule: str) -> Denoiser:
    model = Denoiser()
    model.load_state_dict(checkpoint[f"{shape}_{schedule}"]["state"])
    return model.eval()


def main() -> None:
    torch.set_num_threads(1)  # these networks are tiny: one thread is fastest
    print(f"Training {len(SHAPES) * len(SCHEDULES)} denoisers for {TRAIN_STEPS} steps each")
    checkpoint = train_all()
    path = checkpoint_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(checkpoint, path)
    print(f"saved {path}")


if __name__ == "__main__":
    main()
