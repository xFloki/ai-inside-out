"""Latent diffusion and guidance: the from-scratch implementation.

The generator here has the two stages of a modern image model, in miniature:

1. a VAE turns each image into a small latent code (here 2 numbers) and back;
2. a generative model works only on those codes. It is conditional: it is told which class
   to draw, and classifier-free guidance decides how strongly it listens.

Stage 2 comes in two versions that share one network: a diffusion model that predicts noise,
and a flow matching model that predicts a velocity.

Run the demo from the repository root (it uses the small digits that ship with
scikit-learn, needs no download and takes about a minute):

    uv run python -m lessons.m09_generative_media.l04_latent_diffusion.latent_diffusion
"""

from __future__ import annotations

import itertools
from collections.abc import Callable

import numpy as np
import torch
from torch import nn

from lessons.common.seeds import seed_everything

T = 200  # noise steps of the diffusion model
N_FREQ = 4
HIDDEN = 128
NO_LABEL = 10  # the extra "class" that means: no condition given
P_DROP = 0.15  # how often the label is hidden during training


# region: model
def time_features(t01: torch.Tensor) -> torch.Tensor:
    """The time, scaled to [0, 1], as sines and cosines. (batch,) -> (batch, 8)"""
    freqs = 2.0 ** torch.arange(N_FREQ) * torch.pi / 2
    angles = t01[:, None] * freqs[None, :]
    return torch.cat([torch.sin(angles), torch.cos(angles)], dim=1)


class ConditionalNet(nn.Module):
    """f(x_t, t, label): a small MLP that sees a noisy latent, the time and a class label.

    Trained as a diffusion model its output is the predicted noise; trained with flow
    matching it is the predicted velocity. The label enters as a learned embedding, and
    label 10 is the embedding of "no label".
    """

    def __init__(self, hidden: int = HIDDEN, n_classes: int = 10, label_dim: int = 8):
        super().__init__()
        self.label_embedding = nn.Embedding(n_classes + 1, label_dim)
        self.net = nn.Sequential(
            nn.Linear(2 + 2 * N_FREQ + label_dim, hidden),
            nn.SiLU(),
            nn.Linear(hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, hidden),
            nn.SiLU(),
            nn.Linear(hidden, 2),
        )

    def forward(self, x_t: torch.Tensor, t01: torch.Tensor, label: torch.Tensor) -> torch.Tensor:
        features = [x_t, time_features(t01), self.label_embedding(label)]
        return self.net(torch.cat(features, dim=1))  # (batch, 2)


# endregion


def linear_betas(n_steps: int = T, beta_start: float = 5e-4, beta_end: float = 0.1) -> np.ndarray:
    """The schedule of the diffusion lesson. betas[t] is the noise of step t; betas[0] = 0."""
    return np.concatenate([[0.0], np.linspace(beta_start, beta_end, n_steps)])


def alpha_bars(betas: np.ndarray) -> np.ndarray:
    return np.cumprod(1.0 - betas)


# region: train
def drop_labels(labels: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Hide a random 15% of the labels, so one network learns both with and without them."""
    return np.where(rng.uniform(size=len(labels)) < P_DROP, NO_LABEL, labels)


def diffusion_batch(x0: np.ndarray, alpha_bar: np.ndarray, rng: np.random.Generator):
    """Inputs and target for noise prediction: (x_t, t01, target = the noise)."""
    t = rng.integers(1, len(alpha_bar), size=len(x0))
    eps = rng.normal(size=x0.shape)
    x_t = np.sqrt(alpha_bar[t])[:, None] * x0 + np.sqrt(1 - alpha_bar[t])[:, None] * eps
    return x_t, t / (len(alpha_bar) - 1), eps


def flow_batch(x0: np.ndarray, rng: np.random.Generator):
    """Inputs and target for flow matching: a point on the straight line from data to noise,
    and the line's constant velocity (x_t, t, target = noise - data)."""
    t = rng.uniform(size=len(x0))
    eps = rng.normal(size=x0.shape)
    x_t = (1 - t)[:, None] * x0 + t[:, None] * eps
    return x_t, t, eps - x0


def train(
    model: ConditionalNet,
    latents: np.ndarray,
    labels: np.ndarray,
    *,
    kind: str,
    steps: int,
    rng: np.random.Generator,
    batch_size: int = 256,
    lr: float = 2e-3,
) -> list[float]:
    """Train as ``kind="diffusion"`` (predict noise) or ``kind="flow"`` (predict velocity)."""
    alpha_bar = alpha_bars(linear_betas())
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps)
    losses = []
    for _ in range(steps):
        rows = rng.integers(0, len(latents), size=batch_size)
        x0, label = latents[rows], drop_labels(labels[rows], rng)
        if kind == "diffusion":
            x_t, t01, target = diffusion_batch(x0, alpha_bar, rng)
        else:
            x_t, t01, target = flow_batch(x0, rng)
        prediction = model(_tensor(x_t), _tensor(t01), torch.from_numpy(label))
        loss = torch.mean((prediction - _tensor(target)) ** 2)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()
        losses.append(loss.item())
    return losses


# endregion


def _tensor(array: np.ndarray) -> torch.Tensor:
    return torch.from_numpy(np.asarray(array, dtype=np.float32))


Predictor = Callable[[np.ndarray, float, int], np.ndarray]


def predictor(model: ConditionalNet) -> Predictor:
    """Wrap the network as a NumPy function (x_t, t01, label) -> prediction."""

    def predict(x_t: np.ndarray, t01: float, label: int) -> np.ndarray:
        with torch.no_grad():
            n = len(x_t)
            out = model(_tensor(x_t), torch.full((n,), float(t01)), torch.full((n,), int(label)))
        return out.numpy().astype(np.float64)

    return predict


# region: guidance
def guided(predict: Predictor, x_t: np.ndarray, t01: float, label: int, scale: float) -> np.ndarray:
    """Classifier-free guidance: start from the prediction without the label and move
    ``scale`` times the difference that the label makes."""
    unconditional = predict(x_t, t01, NO_LABEL)
    conditional = predict(x_t, t01, label)
    return unconditional + scale * (conditional - unconditional)


# endregion


# region: samplers
def sample_diffusion(
    predict: Predictor, x_T: np.ndarray, label: int, scale: float, n_steps: int = 20
) -> np.ndarray:
    """Deterministic diffusion sampling (DDIM): estimate the clean point, then re-noise it
    to the next, lower noise level with the same predicted noise. Returns (n_steps + 1, n, 2)."""
    alpha_bar = alpha_bars(linear_betas())
    steps = np.round(np.linspace(T, 0, n_steps + 1)).astype(int)
    x, path = x_T, [x_T]
    for t, t_next in itertools.pairwise(steps):  # (200, 190), (190, 180), ...
        eps = guided(predict, x, t / T, label, scale)
        x0_guess = (x - np.sqrt(1 - alpha_bar[t]) * eps) / np.sqrt(alpha_bar[t])
        x = np.sqrt(alpha_bar[t_next]) * x0_guess + np.sqrt(1 - alpha_bar[t_next]) * eps
        path.append(x)
    return np.stack(path)


def sample_flow(
    predict: Predictor, x_1: np.ndarray, label: int, scale: float, n_steps: int = 20
) -> np.ndarray:
    """Flow matching sampling: follow the predicted velocity from t = 1 (noise) to t = 0
    (data) with Euler steps. Returns (n_steps + 1, n, 2)."""
    times = np.linspace(1.0, 0.0, n_steps + 1)
    x, path = x_1, [x_1]
    for t, t_next in itertools.pairwise(times):  # (1.0, 0.95), (0.95, 0.9), ...
        velocity = guided(predict, x, t, label, scale)
        x = x + (t_next - t) * velocity  # t_next < t: a step against the velocity
        path.append(x)
    return np.stack(path)


# endregion


# region: metrics
def nearest_labels(
    points: np.ndarray, latents: np.ndarray, labels: np.ndarray, k: int = 15
) -> np.ndarray:
    """Label each point by majority vote of the ``k`` nearest real latent codes."""
    out = np.empty(len(points), dtype=np.int64)
    for start in range(0, len(points), 200):
        chunk = points[start : start + 200]
        d2 = ((chunk[:, None, :] - latents[None, :, :]) ** 2).sum(axis=2)
        nearest = np.argpartition(d2, k, axis=1)[:, :k]
        votes = labels[nearest]  # (chunk, k)
        out[start : start + 200] = [np.bincount(row, minlength=10).argmax() for row in votes]
    return out


def path_straightness(path: np.ndarray) -> float:
    """Straight-line distance from start to end divided by the distance actually traveled,
    averaged over the points. 1 means every point moved in a straight line."""
    traveled = np.linalg.norm(np.diff(path, axis=0), axis=2).sum(axis=0)
    direct = np.linalg.norm(path[-1] - path[0], axis=1)
    return float(np.mean(direct / traveled))


# endregion


def main() -> None:
    from sklearn.datasets import load_digits

    from lessons.m09_generative_media.l04_latent_diffusion.tiny_vae import (
        TinyVAE,
        encode_means,
        train_vae,
    )

    digits = load_digits()
    images, labels = (digits.data / 16.0).astype(np.float32), digits.target.astype(np.int64)
    seed_everything(0)
    vae = TinyVAE(n_pixels=64)
    train_vae(vae, images, epochs=60, batch_size=64)
    latents = encode_means(vae, images)
    print(f"Stage 1: a VAE turns {len(images)} digits of 64 pixels into codes of 2 numbers")
    print(f"  codes: mean {latents.mean(axis=0).round(2)}, std {latents.std(axis=0).round(2)}")

    rng = seed_everything(0)
    model = ConditionalNet()
    losses = train(model, latents, labels, kind="diffusion", steps=4000, rng=rng)
    print(
        f"Stage 2: a conditional diffusion model on the codes, loss {np.mean(losses[:50]):.3f} -> {np.mean(losses[-200:]):.3f}"
    )

    x_T = rng.normal(size=(500, 2))
    print("\nAsk for a 3. How many samples land among the 3s, and how spread out are they?")
    print("  guidance   lands among 3s   spread (std)")
    for scale in (0.0, 1.0, 2.0, 4.0, 8.0):
        end = sample_diffusion(predictor(model), x_T, label=3, scale=scale)[-1]
        hits = np.mean(nearest_labels(end, latents, labels) == 3)
        print(f"  {scale:8.1f}   {hits:14.0%}   {end.std(axis=0).mean():12.2f}")


if __name__ == "__main__":
    main()
