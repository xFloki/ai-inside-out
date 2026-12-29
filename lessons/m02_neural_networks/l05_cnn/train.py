"""Train the small CNN on MNIST. About half a minute on 4 CPU cores, no GPU.

    uv run python -m lessons.m02_neural_networks.l05_cnn.train

Downloads MNIST once (11 MB) into .cache/, trains for 6 epochs, and saves the
weights and the training log to .cache/m02_l05_cnn.pt. `export.py` turns that
checkpoint into the files the page loads.
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.data import cache_dir, fetch
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l05_cnn.model import SmallCNN, count_parameters

MNIST_URL = "https://storage.googleapis.com/tensorflow/tf-keras-datasets/mnist.npz"
MNIST_SHA256 = "731c5ac602752760c8e48fbffcf8c3b850d9dc2a2aedcf2cc48468fc17b673d1"

SEED = 0
EPOCHS = 6
BATCH_SIZE = 64
LEARNING_RATE = 2e-3
MAX_SHIFT = 2  # pixels; training digits are nudged so the network tolerates off-center drawings
LOG_EVERY = 50


def checkpoint_path() -> Path:
    return cache_dir() / "m02_l05_cnn.pt"


def load_mnist() -> dict[str, torch.Tensor]:
    """MNIST as tensors: images (N, 1, 28, 28) in [0, 1], labels (N,)."""
    with np.load(fetch(MNIST_URL, "mnist.npz", sha256=MNIST_SHA256)) as data:
        return {
            "x_train": torch.from_numpy(data["x_train"]).float().div(255).unsqueeze(1),
            "y_train": torch.from_numpy(data["y_train"]).long(),
            "x_test": torch.from_numpy(data["x_test"]).float().div(255).unsqueeze(1),
            "y_test": torch.from_numpy(data["y_test"]).long(),
        }


def random_shift(x: torch.Tensor, generator: torch.Generator) -> torch.Tensor:
    """Move the whole batch by up to MAX_SHIFT pixels in each direction."""
    dx, dy = torch.randint(-MAX_SHIFT, MAX_SHIFT + 1, (2,), generator=generator).tolist()
    return torch.roll(x, shifts=(dy, dx), dims=(2, 3))


@torch.no_grad()
def accuracy(model: SmallCNN, x: torch.Tensor, y: torch.Tensor) -> float:
    model.eval()
    correct = sum(
        (model(x[i : i + 1000]).argmax(1) == y[i : i + 1000]).sum().item()
        for i in range(0, len(x), 1000)
    )
    model.train()
    return correct / len(x)


# region: train
def train(data: dict[str, torch.Tensor], epochs: int = EPOCHS, seed: int = SEED) -> dict:
    seed_everything(seed)
    generator = torch.Generator().manual_seed(seed)
    model = SmallCNN()
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    x_train, y_train = data["x_train"], data["y_train"]
    total_steps = epochs * -(-len(x_train) // BATCH_SIZE)
    # Large steps first, small steps last: the learning rate glides down to zero.
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=total_steps)
    log = {"step": [], "loss": [], "test_accuracy": []}
    step = 0
    for _ in range(epochs):
        order = torch.randperm(len(x_train), generator=generator)
        for start in range(0, len(order), BATCH_SIZE):
            batch = order[start : start + BATCH_SIZE]
            x = random_shift(x_train[batch], generator)  # (batch, 1, 28, 28)
            loss = F.cross_entropy(model(x), y_train[batch])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            scheduler.step()
            if step % LOG_EVERY == 0:
                log["step"].append(step)
                log["loss"].append(loss.item())
            step += 1
        log["test_accuracy"].append(accuracy(model, data["x_test"], data["y_test"]))
    return {"state_dict": model.state_dict(), "log": log, "steps": step}


# endregion


def main() -> None:
    data = load_mnist()
    start = time.perf_counter()
    result = train(data)
    seconds = time.perf_counter() - start
    torch.save(result, checkpoint_path())
    model = SmallCNN()
    print(f"parameters: {count_parameters(model):,}")
    print(f"trained {result['steps']:,} steps in {seconds:.0f} s")
    for epoch, acc in enumerate(result["log"]["test_accuracy"], start=1):
        print(f"  epoch {epoch}: test accuracy {acc:.2%}")
    print(f"saved {checkpoint_path()}")


if __name__ == "__main__":
    main()
