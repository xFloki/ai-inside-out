"""Diffusion: add noise in small steps, learn to predict the noise, then remove it.

A denoising diffusion probabilistic model (DDPM) on 2D points. The noise schedule, the
forward process and the sampling loop are plain NumPy. The only learned part is a small
network that looks at a noisy point and the step number and predicts the noise in it.

Run the demo from the repository root (trains for about 15 seconds on a CPU):

    uv run python -m lessons.m09_generative_media.l03_diffusion.diffusion
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import torch
from torch import nn

from lessons.common.data import toy_2d
from lessons.common.seeds import seed_everything

T = 200  # number of noise steps
N_FREQ = 4  # the step number enters the network as sines and cosines at 4 frequencies
HIDDEN = 64


# region: schedule
def linear_betas(n_steps: int = T, beta_start: float = 5e-4, beta_end: float = 0.1) -> np.ndarray:
    """Noise added at each step, growing linearly. Index 0 is unused (beta_0 = 0), so betas[t] is step t.

    These are the values of the DDPM paper (1e-4 to 0.02 over 1,000 steps) scaled for 200 steps.
    """
    return np.concatenate([[0.0], np.linspace(beta_start, beta_end, n_steps)])


def cosine_betas(n_steps: int = T, s: float = 0.008) -> np.ndarray:
    """The cosine schedule: choose how much signal survives, alpha_bar, then derive the betas."""
    t = np.arange(n_steps + 1) / n_steps
    f = np.cos((t + s) / (1 + s) * np.pi / 2) ** 2
    alpha_bar = f / f[0]
    betas = 1.0 - alpha_bar[1:] / alpha_bar[:-1]
    return np.concatenate([[0.0], np.clip(betas, 0.0, 0.999)])


def alpha_bars(betas: np.ndarray) -> np.ndarray:
    """alpha_bar[t] = (1 - beta_1) * ... * (1 - beta_t): the fraction of signal variance left at step t."""
    return np.cumprod(1.0 - betas)


# endregion


# region: forward
def q_sample(x0: np.ndarray, t: np.ndarray, eps: np.ndarray, alpha_bar: np.ndarray) -> np.ndarray:
    """Jump from clean points x0 straight to step t: shrink the signal, add scaled noise."""
    signal = np.sqrt(alpha_bar[t])[:, None]  # (batch, 1)
    noise = np.sqrt(1.0 - alpha_bar[t])[:, None]  # (batch, 1)
    return signal * x0 + noise * eps  # (batch, 2)


def forward_chain(x0: np.ndarray, betas: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """The same process one small step at a time. Returns every step, shape (T + 1, n, 2)."""
    chain = [x0]
    for beta in betas[1:]:
        eps = rng.normal(size=x0.shape)
        chain.append(np.sqrt(1.0 - beta) * chain[-1] + np.sqrt(beta) * eps)
    return np.stack(chain)


# endregion


# region: model
def time_features(t01: torch.Tensor) -> torch.Tensor:
    """Turn the step, scaled to [0, 1], into sines and cosines so the network can tell steps apart."""
    freqs = 2.0 ** torch.arange(N_FREQ) * torch.pi / 2  # quarter turn, half turn, 1 turn, 2 turns
    angles = t01[:, None] * freqs[None, :]  # (batch, 4)
    return torch.cat([torch.sin(angles), torch.cos(angles)], dim=1)  # (batch, 8)


class Denoiser(nn.Module):
    """eps_theta(x_t, t): given noisy points and their step, predict the noise that was added."""

    def __init__(self, hidden: int = HIDDEN):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(2 + 2 * N_FREQ, hidden),
            nn.SiLU(),
            nn.Linear(hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, 2),
        )

    def forward(self, x_t: torch.Tensor, t01: torch.Tensor) -> torch.Tensor:
        return self.net(torch.cat([x_t, time_features(t01)], dim=1))  # (batch, 2)


# endregion


# region: train
def train(
    model: Denoiser,
    data: np.ndarray,
    alpha_bar: np.ndarray,
    *,
    steps: int,
    batch_size: int = 256,
    lr: float = 2e-3,
    rng: np.random.Generator,
) -> list[float]:
    """Algorithm 1 of the DDPM paper. Returns the loss at every training step."""
    n_steps = len(alpha_bar) - 1
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps)
    losses = []
    for _ in range(steps):
        x0 = data[rng.integers(0, len(data), size=batch_size)]  # clean points
        t = rng.integers(1, n_steps + 1, size=batch_size)  # a random step for each
        eps = rng.normal(size=x0.shape)  # the noise the network must find
        x_t = q_sample(x0, t, eps, alpha_bar)  # noisy points

        eps_pred = model(_tensor(x_t), _tensor(t / n_steps))
        loss = torch.mean((eps_pred - _tensor(eps)) ** 2)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()
        losses.append(loss.item())
    return losses


# endregion


def _tensor(array: np.ndarray) -> torch.Tensor:
    return torch.from_numpy(np.asarray(array, dtype=np.float32))


NoisePredictor = Callable[[np.ndarray, float], np.ndarray]


def predictor(model: Denoiser) -> NoisePredictor:
    """Wrap the network as a NumPy function (x_t, t01) -> predicted noise."""

    def predict(x_t: np.ndarray, t01: float) -> np.ndarray:
        with torch.no_grad():
            return (
                model(_tensor(x_t), torch.full((len(x_t),), float(t01))).numpy().astype(np.float64)
            )

    return predict


# region: sample
def p_sample_step(
    x_t: np.ndarray, eps_pred: np.ndarray, z: np.ndarray, beta_t: float, alpha_bar_t: float
) -> np.ndarray:
    """One reverse step: remove the predicted noise, then add back a little fresh noise z."""
    mean = (x_t - beta_t / np.sqrt(1.0 - alpha_bar_t) * eps_pred) / np.sqrt(1.0 - beta_t)
    return mean + np.sqrt(beta_t) * z


def respace(alpha_bar: np.ndarray, n_sampling_steps: int) -> tuple[np.ndarray, np.ndarray]:
    """Pick ``n_sampling_steps`` of the T steps, evenly spaced, and the betas that join them.

    Returns (steps, betas): ``steps`` runs from T down to a small step, and ``betas[i]`` is the
    noise between ``steps[i]`` and the step after it (or step 0 for the last one).
    """
    n_steps = len(alpha_bar) - 1
    steps = np.round(np.linspace(n_steps, n_steps / n_sampling_steps, n_sampling_steps)).astype(int)
    after = np.append(steps[1:], 0)
    return steps, 1.0 - alpha_bar[steps] / alpha_bar[after]


def sample(
    predict_noise: NoisePredictor,
    x_T: np.ndarray,
    alpha_bar: np.ndarray,
    rng: np.random.Generator,
    n_sampling_steps: int | None = None,
) -> np.ndarray:
    """Algorithm 2 of the DDPM paper. Starts from pure noise x_T; returns every step, (steps + 1, n, 2)."""
    n_steps = len(alpha_bar) - 1
    steps, betas = respace(alpha_bar, n_sampling_steps or n_steps)
    x = x_T
    trajectory = [x]
    for i, t in enumerate(steps):
        eps_pred = predict_noise(x, t / n_steps)
        last = i == len(steps) - 1
        z = np.zeros_like(x) if last else rng.normal(size=x.shape)  # no fresh noise at the end
        x = p_sample_step(x, eps_pred, z, betas[i], alpha_bar[t])
        trajectory.append(x)
    return np.stack(trajectory)


# endregion


# ------------------------------------------------------------------------------ data

SHAPES = ("letters", "spiral", "moons")
# The strokes of the letters "A" and "I" as line segments (x1, y1, x2, y2).
LETTER_STROKES = np.array(
    [
        [-0.95, -0.7, -0.55, 0.7],
        [-0.55, 0.7, -0.15, -0.7],
        [-0.79, -0.2, -0.31, -0.2],
        [0.55, -0.7, 0.55, 0.7],
        [0.25, 0.7, 0.85, 0.7],
        [0.25, -0.7, 0.85, -0.7],
    ]
)


def shape_points(name: str, n: int, rng: np.random.Generator) -> np.ndarray:
    """``n`` points of a 2D shape that fits in [-1, 1]²: the training data of this lesson."""
    if name == "letters":
        lengths = np.hypot(
            LETTER_STROKES[:, 2] - LETTER_STROKES[:, 0], LETTER_STROKES[:, 3] - LETTER_STROKES[:, 1]
        )
        stroke = rng.choice(len(LETTER_STROKES), size=n, p=lengths / lengths.sum())
        along = rng.uniform(size=(n, 1))
        start, end = LETTER_STROKES[stroke, :2], LETTER_STROKES[stroke, 2:]
        points = start + along * (end - start) + rng.normal(scale=0.02, size=(n, 2))
    elif name == "spiral":
        turn = np.sqrt(rng.uniform(0.02, 1.0, size=(n, 1)))  # 0 to 1 along the arm
        angle = turn * 2 * np.pi * 1.75  # one arm, one and three quarter turns
        points = turn * np.hstack([np.cos(angle), np.sin(angle)])
        points = points + rng.normal(scale=0.02, size=(n, 2))
    elif name == "moons":
        points, _ = toy_2d(name, n, noise=0.05, seed=int(rng.integers(1 << 31)))
        points = points.astype(np.float64)
    else:
        raise ValueError(f"Unknown shape {name!r}. Choose one of {SHAPES}.")
    return np.round(points, 4)


def cloud_distance(a: np.ndarray, b: np.ndarray) -> float:
    """How far apart two point clouds are: the average distance from each point to the nearest
    point of the other cloud, in both directions (the Chamfer distance). 0 means they overlap."""
    d = np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2)  # (len(a), len(b))
    return float(d.min(axis=1).mean() + d.min(axis=0).mean()) / 2


def main() -> None:
    torch.set_num_threads(1)  # small tensors: one thread is several times faster
    rng = seed_everything(0)
    data = shape_points("letters", 4000, rng)
    betas = linear_betas()
    alpha_bar = alpha_bars(betas)
    print(f"Schedule: {T} steps, beta from {betas[1]:.4f} to {betas[-1]:.2f}")
    for t in (0, 50, 100, 200):
        print(f"  step {t:3d}: signal kept sqrt(alpha_bar) = {np.sqrt(alpha_bar[t]):.3f}")

    model = Denoiser()
    losses = train(model, data, alpha_bar, steps=3000, rng=rng)
    print(
        f"\nTrained for {len(losses)} steps: loss {np.mean(losses[:50]):.3f} -> {np.mean(losses[-50:]):.3f}"
    )

    x_T = rng.normal(size=(1000, 2))
    trajectory = sample(predictor(model), x_T, alpha_bar, rng)
    reference = shape_points("letters", 1000, rng)
    print("\nDistance from the samples to fresh data, as the noise is removed:")
    for step in (200, 150, 100, 50, 0):
        print(f"  step {step:3d}: {cloud_distance(trajectory[T - step], reference):.3f}")
    print(
        f"  (two fresh sets of data points are {cloud_distance(data[:1000], reference):.3f} apart)"
    )


if __name__ == "__main__":
    main()
