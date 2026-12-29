"""Training runs with one thing wrong in each, for the final test "Training models".

Every run trains the same small network on the same 8 x 8 pictures of handwritten digits.
Between the healthy run and a broken one, only the lines of its `Setup` differ, so whatever
looks wrong in its curve comes from that change.

    uv run python -m lessons.common.final_tests.runs
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from sklearn.datasets import load_digits

SEED = 0
CLASSES = 10
N_VAL = 500


@dataclass(frozen=True)
class Setup:
    """One training run. The defaults are the healthy one."""

    name: str
    lr: float = 0.3
    hidden: int = 64
    n_train: int = 1000
    batch_size: int = 32
    steps: int = 600
    zero_init: bool = False
    shuffled_labels: bool = False
    sorted_batches: bool = False


HEALTHY = Setup("healthy")
SETUPS = {
    setup.name: setup
    for setup in (
        HEALTHY,
        replace(HEALTHY, name="lr_too_high", lr=1.5),
        replace(HEALTHY, name="lr_too_low", lr=0.0005),
        replace(HEALTHY, name="overfit", n_train=40, steps=1500),
        replace(HEALTHY, name="zero_init", zero_init=True),
        replace(HEALTHY, name="shuffled_labels", shuffled_labels=True, steps=6000),
        replace(HEALTHY, name="sorted_batches", sorted_batches=True),
    )
}


def digits(n_train: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """X_train, y_train, X_val, y_val. Pixels go from 0 to 1. The last 500 pictures validate."""
    X, y = load_digits(return_X_y=True)
    order = np.random.default_rng(SEED).permutation(len(X))
    X, y = X[order] / 16.0, y[order]
    return X[:n_train], y[:n_train], X[-N_VAL:], y[-N_VAL:]


def log_softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=1, keepdims=True))


def forward(params: list[np.ndarray], X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Hidden activations (batch, hidden) and log-probabilities (batch, 10)."""
    W1, b1, W2, b2 = params
    h = np.maximum(0.0, X @ W1 + b1)
    return h, log_softmax(h @ W2 + b2)


def evaluate(params: list[np.ndarray], X: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Mean cross-entropy and accuracy."""
    logp = forward(params, X)[1]
    return float(-logp[np.arange(len(y)), y].mean()), float((logp.argmax(axis=1) == y).mean())


def gradients(params: list[np.ndarray], X: np.ndarray, y: np.ndarray) -> list[np.ndarray]:
    _, _, W2, _ = params
    h, logp = forward(params, X)
    d2 = np.exp(logp)
    d2[np.arange(len(y)), y] -= 1.0
    d2 /= len(y)
    d1 = (d2 @ W2.T) * (h > 0)
    return [X.T @ d1, d1.sum(axis=0), h.T @ d2, d2.sum(axis=0)]


def train(setup: Setup, points: int = 60) -> dict[str, list[float]]:
    """The log of a run: loss and accuracy on both sets, `points` times, evenly spaced."""
    return run(setup, points)[1]


def run(setup: Setup, points: int = 60) -> tuple[list[np.ndarray], dict[str, list[float]]]:
    """Plain SGD. Returns the final parameters and the log."""
    rng = np.random.default_rng(SEED)
    X, y, X_val, y_val = digits(setup.n_train)
    if setup.shuffled_labels:
        y = rng.permutation(y)
    if setup.sorted_batches:
        order = np.argsort(y, kind="stable")
        X, y = X[order], y[order]

    sizes = [(X.shape[1], setup.hidden), (setup.hidden, CLASSES)]
    params: list[np.ndarray] = []
    for n_in, n_out in sizes:
        W = rng.normal(size=(n_in, n_out)) * np.sqrt(2.0 / n_in)
        params += [np.zeros_like(W) if setup.zero_init else W, np.zeros(n_out)]

    log: dict[str, list[float]] = {
        "step": [],
        "train": [],
        "val": [],
        "train_accuracy": [],
        "val_accuracy": [],
    }
    every = setup.steps // points
    for step in range(setup.steps + 1):
        if step % every == 0:
            log["step"].append(step)
            for split, (inputs, labels) in {"train": (X, y), "val": (X_val, y_val)}.items():
                loss, accuracy = evaluate(params, inputs, labels)
                log[split].append(loss)
                log[f"{split}_accuracy"].append(accuracy)
        if setup.sorted_batches:
            batch = np.arange(step * setup.batch_size, (step + 1) * setup.batch_size) % len(X)
        else:
            batch = rng.choice(len(X), size=min(setup.batch_size, len(X)), replace=False)
        for param, grad in zip(params, gradients(params, X[batch], y[batch]), strict=True):
            param -= setup.lr * grad
    return params, log


def main() -> None:
    print("run              step  train loss  val loss  train acc  val acc")
    for name, setup in SETUPS.items():
        log = train(setup)
        for i in (0, 5, 20, 40, 60):
            print(
                f"{name:16s} {log['step'][i]:4d}  {log['train'][i]:10.3f}  {log['val'][i]:8.3f}"
                f"  {log['train_accuracy'][i]:9.2f}  {log['val_accuracy'][i]:7.2f}"
            )


if __name__ == "__main__":
    main()
