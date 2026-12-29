"""Autoencoders and VAEs: the from-scratch implementation.

An autoencoder squeezes a 28 x 28 image through a code of two numbers and learns to
rebuild the image from the code. A variational autoencoder (VAE) adds noise to the
code and a penalty that keeps all codes near the origin, so that every point of the
plane decodes to something that looks like a digit.

Run the demo from the repository root (it trains on the small digits that ship with
scikit-learn, so it needs no download and takes about five seconds):

    uv run python -m lessons.m09_generative_media.l01_autoencoders_vae.vae
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything

LATENT_DIM = 2
HIDDEN = (256, 128)  # encoder widths; the decoder mirrors them


# region: model
class VAE(nn.Module):
    """Encoder: image -> (mu, log_var). Decoder: z -> image. Both are small MLPs.

    With ``variational=False`` the same network is a plain autoencoder: the code is
    ``mu`` itself, no noise is added and ``log_var`` is ignored.
    """

    def __init__(self, n_pixels: int = 784, variational: bool = True):
        super().__init__()
        h1, h2 = HIDDEN
        self.variational = variational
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
        h = self.encoder(x)  # (batch, 128)
        return self.to_mu(h), self.to_log_var(h)  # each (batch, 2)

    def decode(self, z: torch.Tensor) -> torch.Tensor:
        return self.decoder(z)  # (batch, n_pixels) logits; sigmoid turns them into pixels

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        mu, log_var = self.encode(x)
        z = reparameterize(mu, log_var, torch.randn_like(mu)) if self.variational else mu
        return self.decode(z), mu, log_var


# endregion


# region: reparameterize
def reparameterize(mu: torch.Tensor, log_var: torch.Tensor, eps: torch.Tensor) -> torch.Tensor:
    """Sample z ~ N(mu, sigma²) as a deterministic function of (mu, sigma) plus outside noise.

    Because the randomness ``eps`` comes from outside, gradients flow through mu and sigma.
    """
    sigma = torch.exp(0.5 * log_var)  # log_var = log(sigma²), so sigma = exp(log_var / 2)
    return mu + sigma * eps


# endregion


# region: loss
def kl_divergence(mu: torch.Tensor, log_var: torch.Tensor) -> torch.Tensor:
    """KL( N(mu, sigma²) || N(0, 1) ) per example, summed over the latent dimensions."""
    return 0.5 * torch.sum(mu**2 + log_var.exp() - 1.0 - log_var, dim=1)  # (batch,)


def reconstruction_loss(logits: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
    """Binary cross-entropy between the decoded image and the input, summed over pixels."""
    return F.binary_cross_entropy_with_logits(logits, x, reduction="none").sum(dim=1)  # (batch,)


def vae_loss(
    logits: torch.Tensor,
    x: torch.Tensor,
    mu: torch.Tensor,
    log_var: torch.Tensor,
    beta: float = 1.0,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Reconstruction + beta * KL, averaged over the batch (papers call it the negative ELBO)."""
    recon = reconstruction_loss(logits, x).mean()
    kl = kl_divergence(mu, log_var).mean()
    return recon + beta * kl, recon, kl


# endregion


# region: train
def train(
    model: VAE,
    images: np.ndarray,
    *,
    epochs: int,
    batch_size: int = 128,
    lr: float = 1e-3,
    beta: float = 1.0,
    seed: int = 0,
    log: bool = False,
) -> list[dict[str, float]]:
    """Train on ``images`` of shape (n, n_pixels) with values in [0, 1]. Returns per-epoch losses.

    ``beta`` weighs the KL term of the VAE: 1 is the standard loss, 0 switches the term off.
    """
    rng = seed_everything(seed)
    x_all = torch.from_numpy(images.astype(np.float32))
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    history = []
    for epoch in range(epochs):
        order = torch.from_numpy(rng.permutation(len(x_all)))
        totals = np.zeros(2)
        for start in range(0, len(x_all), batch_size):
            x = x_all[order[start : start + batch_size]]  # (batch, n_pixels)
            logits, mu, log_var = model(x)
            if model.variational:
                loss, recon, kl = vae_loss(logits, x, mu, log_var, beta)
            else:
                loss = recon = reconstruction_loss(logits, x).mean()
                kl = torch.zeros(())
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            totals += np.array([recon.item(), kl.item()]) * len(x)
        recon_mean, kl_mean = totals / len(x_all)
        history.append({"epoch": epoch + 1, "recon": float(recon_mean), "kl": float(kl_mean)})
        if log:
            print(f"  epoch {epoch + 1:2d}  reconstruction {recon_mean:7.2f}  KL {kl_mean:5.2f}")
    return history


# endregion


# region: decode_numpy
def decoder_weights(model: VAE) -> dict[str, np.ndarray]:
    """The decoder's three layers as NumPy arrays: W1 (128, 2), W2 (256, 128), W3 (784, 256)."""
    linears = [m for m in model.decoder if isinstance(m, nn.Linear)]
    weights = {}
    for i, linear in enumerate(linears, start=1):
        weights[f"W{i}"] = linear.weight.detach().numpy()
        weights[f"b{i}"] = linear.bias.detach().numpy()
    return weights


def decode_numpy(weights: dict[str, np.ndarray], z: np.ndarray) -> np.ndarray:
    """The whole decoder without PyTorch: z (n, 2) -> pixels (n, 784) in [0, 1].

    The page runs exactly these four lines in your browser every time you move the point.
    """
    h1 = np.maximum(0.0, z @ weights["W1"].T + weights["b1"])  # (n, 128)
    h2 = np.maximum(0.0, h1 @ weights["W2"].T + weights["b2"])  # (n, 256)
    logits = h2 @ weights["W3"].T + weights["b3"]  # (n, 784)
    return 1.0 / (1.0 + np.exp(-logits))


# endregion


def ascii_image(pixels: np.ndarray, side: int) -> str:
    """Draw a flat image with values in [0, 1] as text, darkest to brightest."""
    ramp = " .:-=+*#%@"
    rows = pixels.reshape(side, side)
    return "\n".join("".join(ramp[int(v * 9.999)] * 2 for v in row) for row in rows)


def load_small_digits() -> tuple[np.ndarray, np.ndarray]:
    """The 1,797 digits of 8 x 8 pixels that ship with scikit-learn, scaled to [0, 1]."""
    from sklearn.datasets import load_digits

    digits = load_digits()
    return (digits.data / 16.0).astype(np.float32), digits.target


def main() -> None:
    images, labels = load_small_digits()
    seed_everything(0)
    model = VAE(n_pixels=64, variational=True)
    print(f"Training a VAE on {len(images)} digits of 8 x 8 pixels (2 latent dimensions)")
    history = train(model, images, epochs=60, batch_size=64, seed=0)
    for row in history[:1] + history[9::10]:
        print(f"  epoch {row['epoch']:2d}  reconstruction {row['recon']:6.2f}  KL {row['kl']:5.2f}")

    with torch.no_grad():
        mu, log_var = model.encode(torch.from_numpy(images[:1]))
    sigma = torch.exp(0.5 * log_var)
    print(f"\nThe first digit is a {labels[0]}. The encoder gives it")
    print(f"  mu    = {np.round(mu[0].numpy(), 3)}")
    print(f"  sigma = {np.round(sigma[0].numpy(), 3)}")
    print(f"  KL    = {kl_divergence(mu, log_var).item():.3f}")
    print("\nDecoding mu back to an image:")
    print(ascii_image(decode_numpy(decoder_weights(model), mu.numpy())[0], side=8))
    print("\nDecoding z = (0, 0), the center of the latent space:")
    print(
        ascii_image(decode_numpy(decoder_weights(model), np.zeros((1, 2), np.float32))[0], side=8)
    )


if __name__ == "__main__":
    main()
