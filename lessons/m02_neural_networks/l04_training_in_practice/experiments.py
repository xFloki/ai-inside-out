"""Six small experiments, one for each training choice the lesson covers.

Every experiment changes one thing and keeps the rest fixed, so the curves on
the page differ for one reason only. Each takes a second or two on a CPU.

    uv run python -m lessons.m02_neural_networks.l04_training_in_practice.experiments
"""

from __future__ import annotations

import numpy as np

from lessons.common.data import toy_2d
from lessons.common.seeds import make_rng
from lessons.m02_neural_networks.l04_training_in_practice.network import init_mlp, train
from lessons.m02_neural_networks.l04_training_in_practice.optimizers import (
    OPTIMIZERS,
    SGD,
    Adam,
    cosine_schedule,
)

SEED = 0
SIZES = [2, 16, 16, 1]
LEARNING_RATES = [0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 2.0]


def moons(n: int, noise: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    X, y = toy_2d("moons", n=n, noise=noise, seed=seed)
    return X.astype(np.float64), y.astype(np.float64)


# region: init_experiment
def activation_scale(
    gain: float, activation: str, depth: int = 10, width: int = 100
) -> list[float]:
    """Push 1,000 random inputs through `depth` layers and measure each layer's output.

    Weights are drawn from N(0, gain / width). Returns the standard deviation
    of the activations after each layer: the size of the signal that is left.
    """
    rng = make_rng(SEED)
    h = rng.normal(size=(1000, width))
    scales = []
    for _ in range(depth):
        W = rng.normal(size=(width, width)) * np.sqrt(gain / width)
        z = h @ W.T
        h = np.tanh(z) if activation == "tanh" else np.maximum(0.0, z)
        scales.append(float(h.std()))
    return scales


# endregion


def initialization() -> dict:
    return {
        "depth": 10,
        "width": 100,
        "runs": [
            {"activation": "tanh", "gain": 0.25, "label": "too small", "std": activation_scale(0.25, "tanh")},
            {"activation": "tanh", "gain": 1.0, "label": "Xavier", "std": activation_scale(1.0, "tanh")},
            {"activation": "tanh", "gain": 4.0, "label": "too large", "std": activation_scale(4.0, "tanh")},
            {"activation": "relu", "gain": 1.0, "label": "Xavier", "std": activation_scale(1.0, "relu")},
            {"activation": "relu", "gain": 2.0, "label": "He", "std": activation_scale(2.0, "relu")},
        ],
    }  # fmt: skip


def optimizers_on_a_network(steps: int = 300) -> dict:
    """The race again, on a real network: 2-16-16-1 on the moons dataset, full batch.

    Each optimizer tries every learning rate and enters with the one that ends lowest.
    """
    X, y = moons(200, 0.1, SEED)
    runs = []
    for name in ("sgd", "momentum", "adam"):
        tries = []
        for lr in LEARNING_RATES:
            rng = make_rng(SEED)
            log = train(init_mlp(SIZES, rng), OPTIMIZERS[name](lr), X, y, steps, rng, log_every=5)
            tries.append({"optimizer": name, "lr": lr, "step": log["step"], "loss": log["train"]})
        runs.append(min(tries, key=lambda run: run["loss"][-1]))
    return {"sizes": SIZES, "steps": steps, "learning_rates": LEARNING_RATES, "runs": runs}


def batch_size(steps: int = 300) -> dict:
    """The same network and learning rate, with the gradient taken from 4, 32 or all 256 points."""
    X, y = moons(256, 0.1, SEED)
    runs = []
    for size in (4, 32, None):
        rng = make_rng(SEED)
        params = init_mlp(SIZES, rng)
        log = train(params, SGD(0.3), X, y, steps, rng, batch_size=size, log_every=2)
        runs.append({"batch_size": size or len(X), "step": log["step"], "loss": log["train"]})
    return {"n": len(X), "lr": 0.3, "steps": steps, "runs": runs}


class Scheduled:
    """Wrap an optimizer so that its learning rate follows the cosine schedule."""

    def __init__(self, optimizer, total_steps: int, warmup_steps: int = 0) -> None:
        self.optimizer, self.base_lr = optimizer, optimizer.lr
        self.total_steps, self.warmup_steps, self.t = total_steps, warmup_steps, 0

    def step(self, params, grads) -> None:
        self.optimizer.lr = cosine_schedule(
            self.t, self.total_steps, self.base_lr, self.warmup_steps
        )
        self.optimizer.step(params, grads)
        self.t += 1


def schedule(steps: int = 600, lr: float = 1.0) -> dict:
    """Mini-batches of 4 and a large learning rate: held constant, or gliding down to zero."""
    X, y = moons(256, 0.1, SEED)
    runs = []
    for label in ("constant", "cosine"):
        rng = make_rng(SEED)
        optimizer = SGD(lr) if label == "constant" else Scheduled(SGD(lr), steps)
        log = train(init_mlp(SIZES, rng), optimizer, X, y, steps, rng, batch_size=4, log_every=4)
        runs.append({"schedule": label, "step": log["step"], "loss": log["train"]})
    lrs = [cosine_schedule(t, steps, lr) for t in range(0, steps + 1, 4)]
    return {"lr": lr, "batch_size": 4, "steps": steps, "runs": runs, "cosine_lr": lrs}


def normalization(steps: int = 300) -> dict:
    """The same data in awkward units (x2 multiplied by 20 and shifted by 50), raw and standardized."""
    X, y = moons(200, 0.1, SEED)
    raw = X * np.array([1.0, 20.0]) + np.array([0.0, 50.0])
    standardized = (raw - raw.mean(axis=0)) / raw.std(axis=0)
    runs = []
    for label, inputs, lr in (
        ("raw", raw, 0.1),
        ("raw", raw, 0.001),
        ("standardized", standardized, 0.1),
    ):
        rng = make_rng(SEED)
        log = train(init_mlp(SIZES, rng), SGD(lr), inputs, y, steps, rng, log_every=5)
        runs.append({"inputs": label, "lr": lr, "step": log["step"], "loss": log["train"]})
    return {"scale": [1.0, 20.0], "shift": [0.0, 50.0], "steps": steps, "runs": runs}


def dropout(steps: int = 1500) -> dict:
    """A wide network on only 80 noisy points: with nothing to stop it, it memorizes them."""
    X, y = moons(80, 0.3, SEED)
    X_val, y_val = moons(1000, 0.3, SEED + 1)
    runs = []
    for rate in (0.0, 0.5):
        rng = make_rng(SEED)
        params = init_mlp([2, 64, 64, 1], rng)
        log = train(
            params, Adam(0.01), X, y, steps, rng,
            dropout=rate, X_val=X_val, y_val=y_val, log_every=20,
        )  # fmt: skip
        runs.append(
            {"dropout": rate, "step": log["step"], "train": log["train"], "val": log["val"]}
        )
    return {"n_train": 80, "n_val": 1000, "sizes": [2, 64, 64, 1], "steps": steps, "runs": runs}


def main() -> None:
    print("initialization: activation std after layers 1, 5, 10")
    for run in initialization()["runs"]:
        std = run["std"]
        print(
            f"  {run['activation']:5s} gain {run['gain']:<5} {std[0]:.3f}  {std[4]:.3f}  {std[9]:.4f}"
        )
    print("optimizers on a network: loss after 300 steps")
    for run in optimizers_on_a_network()["runs"]:
        print(f"  {run['optimizer']:9s} {run['loss'][-1]:.3f}")
    print("batch size: loss after 300 steps, and how much it jitters over the last 50")
    for run in batch_size()["runs"]:
        tail = np.array(run["loss"][-25:])
        print(f"  batch {run['batch_size']:3d}  {tail[-1]:.3f}  (std {tail.std():.4f})")
    print("schedule: mean loss over the last 100 steps")
    for run in schedule()["runs"]:
        print(f"  {run['schedule']:9s} {np.mean(run['loss'][-25:]):.3f}")
    print("normalization: loss after 300 steps")
    for run in normalization()["runs"]:
        print(f"  {run['inputs']:13s} lr {run['lr']:<6} {run['loss'][-1]:.3f}")
    print("dropout: train and validation loss after 1,500 steps")
    for run in dropout()["runs"]:
        print(
            f"  p = {run['dropout']}: train {run['train'][-1]:.3f}  validation {run['val'][-1]:.3f}  (best validation {min(run['val']):.3f})"
        )


if __name__ == "__main__":
    main()
