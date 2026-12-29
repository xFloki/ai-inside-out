"""Train the two models the page uses, on MNIST: a plain autoencoder and a VAE.

    uv run python -m lessons.m09_generative_media.l01_autoencoders_vae.train

Downloads MNIST once (11 MB, into .cache/), trains both models for 30 epochs each and
saves them to .cache/m09_l01_vae/checkpoint.pt. About 4 minutes on 4 CPU cores, no GPU.
``export.py`` turns the checkpoint into the files the page reads.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from lessons.common.data import cache_dir, fetch
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l01_autoencoders_vae.vae import VAE, train

# The copy of MNIST that Keras hosts: four uint8 arrays in one .npz file.
MNIST_URL = "https://storage.googleapis.com/tensorflow/tf-keras-datasets/mnist.npz"
MNIST_SHA256 = "731c5ac602752760c8e48fbffcf8c3b850d9dc2a2aedcf2cc48468fc17b673d1"
SEED = 0
EPOCHS = 30


def load_mnist() -> dict[str, np.ndarray]:
    """MNIST as flat float32 images in [0, 1]: 60,000 for training and 10,000 for testing."""
    path = fetch(MNIST_URL, "mnist.npz", sha256=MNIST_SHA256)
    with np.load(path) as raw:
        return {
            "x_train": (raw["x_train"].reshape(-1, 784) / 255.0).astype(np.float32),
            "y_train": raw["y_train"].astype(np.int64),
            "x_test": (raw["x_test"].reshape(-1, 784) / 255.0).astype(np.float32),
            "y_test": raw["y_test"].astype(np.int64),
        }


def checkpoint_path() -> Path:
    return cache_dir() / "m09_l01_vae" / "checkpoint.pt"


def train_both(images: np.ndarray, epochs: int = EPOCHS, log: bool = True) -> dict:
    """Train the autoencoder and the VAE from the same seed. Returns weights and loss histories."""
    out = {}
    for name, variational in (("ae", False), ("vae", True)):
        if log:
            print(f"Training the {'VAE' if variational else 'plain autoencoder'}")
        seed_everything(SEED)
        model = VAE(n_pixels=images.shape[1], variational=variational)
        history = train(model, images, epochs=epochs, seed=SEED, log=log)
        out[name] = {"state": model.state_dict(), "history": history}
    return out


def load_models(checkpoint: dict, n_pixels: int = 784) -> dict[str, VAE]:
    models = {}
    for name, variational in (("ae", False), ("vae", True)):
        model = VAE(n_pixels=n_pixels, variational=variational)
        model.load_state_dict(checkpoint[name]["state"])
        models[name] = model.eval()
    return models


def main() -> None:
    data = load_mnist()
    checkpoint = train_both(data["x_train"])
    path = checkpoint_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(checkpoint, path)
    print(f"saved {path}")


if __name__ == "__main__":
    main()
