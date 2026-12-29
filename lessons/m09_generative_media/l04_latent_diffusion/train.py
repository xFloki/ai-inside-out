"""Train the three models the page uses, on MNIST.

    uv run python -m lessons.m09_generative_media.l04_latent_diffusion.train

1. a VAE with a 2D latent (30 epochs, about 1.5 minutes on 4 CPU cores);
2. a conditional diffusion model on the latent codes (20,000 steps, about 1 minute);
3. a conditional flow matching model on the same codes (20,000 steps, about 1 minute).

Downloads MNIST once (11 MB, into .cache/) and saves .cache/m09_l04_latent/checkpoint.pt.
``export.py`` turns the checkpoint into the files the page reads.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from lessons.common.data import cache_dir, fetch
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l04_latent_diffusion.latent_diffusion import ConditionalNet, train
from lessons.m09_generative_media.l04_latent_diffusion.tiny_vae import (
    TinyVAE,
    encode_means,
    train_vae,
)

MNIST_URL = "https://storage.googleapis.com/tensorflow/tf-keras-datasets/mnist.npz"
MNIST_SHA256 = "731c5ac602752760c8e48fbffcf8c3b850d9dc2a2aedcf2cc48468fc17b673d1"
SEED = 0
VAE_EPOCHS = 30
TRAIN_STEPS = 20_000
KINDS = ("diffusion", "flow")


def load_mnist() -> tuple[np.ndarray, np.ndarray]:
    """The 60,000 training digits as flat float32 images in [0, 1], and their labels."""
    path = fetch(MNIST_URL, "mnist.npz", sha256=MNIST_SHA256)
    with np.load(path) as raw:
        images = (raw["x_train"].reshape(-1, 784) / 255.0).astype(np.float32)
        return images, raw["y_train"].astype(np.int64)


def checkpoint_path() -> Path:
    return cache_dir() / "m09_l04_latent" / "checkpoint.pt"


def train_everything(
    images: np.ndarray,
    labels: np.ndarray,
    *,
    vae_epochs: int = VAE_EPOCHS,
    steps: int = TRAIN_STEPS,
    log: bool = True,
) -> dict:
    """Stage 1, then both versions of stage 2. Returns weights, latent codes and losses."""
    seed_everything(SEED)
    vae = TinyVAE(n_pixels=images.shape[1])
    vae_history = train_vae(vae, images, epochs=vae_epochs, seed=SEED)
    latents = encode_means(vae, images)
    if log:
        print(f"VAE: loss {vae_history[0]:.1f} -> {vae_history[-1]:.1f}, "
              f"codes std {latents.std(axis=0).round(2)}")  # fmt: skip
    checkpoint = {
        "vae": vae.state_dict(),
        "vae_history": vae_history,
        "latents": torch.from_numpy(latents),
        "labels": torch.from_numpy(labels),
    }
    for kind in KINDS:
        rng = seed_everything(SEED)
        model = ConditionalNet()
        losses = train(model, latents, labels, kind=kind, steps=steps, rng=rng)
        checkpoint[kind] = {"state": model.state_dict(), "losses": losses}
        if log:
            print(f"{kind}: loss {np.mean(losses[:100]):.3f} -> {np.mean(losses[-500:]):.3f}")
    return checkpoint


def load_models(checkpoint: dict, n_pixels: int = 784) -> dict:
    vae = TinyVAE(n_pixels=n_pixels)
    vae.load_state_dict(checkpoint["vae"])
    models = {"vae": vae.eval()}
    for kind in KINDS:
        model = ConditionalNet()
        model.load_state_dict(checkpoint[kind]["state"])
        models[kind] = model.eval()
    return models


def main() -> None:
    images, labels = load_mnist()
    checkpoint = train_everything(images, labels)
    path = checkpoint_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(checkpoint, path)
    print(f"saved {path}")


if __name__ == "__main__":
    main()
