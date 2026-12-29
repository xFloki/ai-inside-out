"""A compact VAE with a 2D latent, so this lesson has a latent space to diffuse in.

The lesson "Autoencoders and VAEs" builds and explains this model step by step. Here it is
only the first stage: it turns a 28 x 28 digit into 2 numbers and back.
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything

LATENT_DIM = 2


class TinyVAE(nn.Module):
    def __init__(self, n_pixels: int = 784, hidden: tuple[int, int] = (256, 128)):
        super().__init__()
        h1, h2 = hidden
        self.encoder = nn.Sequential(
            nn.Linear(n_pixels, h1), nn.ReLU(), nn.Linear(h1, h2), nn.ReLU()
        )
        self.to_mu = nn.Linear(h2, LATENT_DIM)
        self.to_log_var = nn.Linear(h2, LATENT_DIM)
        self.decoder = nn.Sequential(
            nn.Linear(LATENT_DIM, h2),
            nn.ReLU(),
            nn.Linear(h2, h1),
            nn.ReLU(),
            nn.Linear(h1, n_pixels),
        )

    def encode(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.encoder(x)
        return self.to_mu(h), self.to_log_var(h)

    def decode(self, z: torch.Tensor) -> torch.Tensor:
        return torch.sigmoid(self.decoder(z))  # (batch, n_pixels) in [0, 1]


def train_vae(
    model: TinyVAE, images: np.ndarray, *, epochs: int, batch_size: int = 128, seed: int = 0
) -> list[float]:
    """Minimize reconstruction + KL. Returns the mean loss of every epoch."""
    rng = seed_everything(seed)
    x_all = torch.from_numpy(images.astype(np.float32))
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    history = []
    for _ in range(epochs):
        order = torch.from_numpy(rng.permutation(len(x_all)))
        total = 0.0
        for start in range(0, len(x_all), batch_size):
            x = x_all[order[start : start + batch_size]]
            mu, log_var = model.encode(x)
            z = mu + torch.exp(0.5 * log_var) * torch.randn_like(mu)
            recon = F.binary_cross_entropy_with_logits(model.decoder(z), x, reduction="none").sum(
                dim=1
            )
            kl = 0.5 * torch.sum(mu**2 + log_var.exp() - 1.0 - log_var, dim=1)
            loss = (recon + kl).mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item() * len(x)
        history.append(total / len(x_all))
    return history


def encode_means(model: TinyVAE, images: np.ndarray) -> np.ndarray:
    """The latent code (the mean mu) of every image. Shape (n, 2)."""
    with torch.no_grad():
        return (
            model.encode(torch.from_numpy(images.astype(np.float32)))[0].numpy().astype(np.float64)
        )


def decoder_weights(model: TinyVAE) -> dict[str, np.ndarray]:
    linears = [m for m in model.decoder if isinstance(m, nn.Linear)]
    out = {}
    for i, linear in enumerate(linears, start=1):
        out[f"W{i}"] = linear.weight.detach().numpy()
        out[f"b{i}"] = linear.bias.detach().numpy()
    return out
