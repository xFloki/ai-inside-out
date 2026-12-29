"""A small MLP in NumPy whose training loop accepts any optimizer from `optimizers.py`.

The network is the one from the MLP lesson (layers of weighted sums and
activations, a sigmoid output, cross-entropy loss), written again here with the
three things this lesson adds: a choice of starting scale for the weights,
dropout, and mini-batches.

    uv run python -m lessons.m02_neural_networks.l04_training_in_practice.network
"""

from __future__ import annotations

import itertools

import numpy as np

from lessons.common.data import toy_2d
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l04_training_in_practice.optimizers import OPTIMIZERS

Arrays = list[np.ndarray]


# region: init
def init_mlp(sizes: list[int], rng: np.random.Generator, gain: float = 2.0) -> Arrays:
    """Parameters [W1, b1, W2, b2, ...] with weights drawn from N(0, gain / n_in).

    gain = 2 is He initialization, right for ReLU layers; gain = 1 is the
    choice for tanh layers (Xavier initialization, for layers of equal width).
    """
    params = []
    for n_in, n_out in itertools.pairwise(sizes):
        params.append(rng.normal(size=(n_out, n_in)) * np.sqrt(gain / n_in))
        params.append(np.zeros(n_out))
    return params


# endregion


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-z))


# region: forward
def forward(
    params: Arrays, X: np.ndarray, dropout: float = 0.0, rng: np.random.Generator | None = None
) -> tuple[np.ndarray, list[np.ndarray], list[np.ndarray]]:
    """Run a batch through the network. X: (batch, n_inputs). Returns p: (batch,).

    With dropout > 0 (training only), each hidden activation is set to 0 with
    that probability, and the survivors are scaled up so the expected sum stays
    the same. At test time nothing is dropped and nothing needs rescaling.
    """
    activations, masks = [X], []
    n_layers = len(params) // 2
    for i in range(n_layers):
        W, b = params[2 * i], params[2 * i + 1]
        z = activations[-1] @ W.T + b  # (batch, n_out)
        if i == n_layers - 1:
            return sigmoid(z[:, 0]), activations, masks
        h = np.maximum(0.0, z)  # ReLU
        mask = np.ones_like(h)
        if dropout > 0.0 and rng is not None:
            mask = (rng.random(h.shape) >= dropout) / (1.0 - dropout)
        activations.append(h * mask)
        masks.append(mask)
    raise ValueError("the network needs at least one layer")


# endregion


def cross_entropy(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def backward(
    params: Arrays,
    p: np.ndarray,
    y: np.ndarray,
    activations: list[np.ndarray],
    masks: list[np.ndarray],
) -> Arrays:
    """Gradients of the mean cross-entropy, in the same order as `params`."""
    grads: Arrays = [np.empty(0)] * len(params)
    delta = ((p - y) / len(y))[:, None]  # (batch, 1): sigmoid + cross-entropy
    for i in reversed(range(len(params) // 2)):
        grads[2 * i] = delta.T @ activations[i]
        grads[2 * i + 1] = delta.sum(axis=0)
        if i > 0:
            # Back through the layer, the dropout mask and the ReLU (a > 0 exactly where z > 0).
            delta = (delta @ params[2 * i]) * masks[i - 1] * (activations[i] > 0)
    return grads


def evaluate(params: Arrays, X: np.ndarray, y: np.ndarray) -> float:
    return cross_entropy(forward(params, X)[0], y)


# region: train
def train(
    params: Arrays,
    optimizer,
    X: np.ndarray,
    y: np.ndarray,
    steps: int,
    rng: np.random.Generator,
    batch_size: int | None = None,
    dropout: float = 0.0,
    X_val: np.ndarray | None = None,
    y_val: np.ndarray | None = None,
    log_every: int = 10,
) -> dict[str, list[float]]:
    """The training loop. Every line of it is one of this lesson's choices."""
    log: dict[str, list[float]] = {"step": [], "train": [], "val": []}
    for step in range(steps + 1):
        if step % log_every == 0:
            log["step"].append(step)
            log["train"].append(evaluate(params, X, y))
            if X_val is not None and y_val is not None:
                log["val"].append(evaluate(params, X_val, y_val))
        if step == steps:
            break
        if batch_size is None:
            X_batch, y_batch = X, y  # full batch: the exact gradient
        else:
            batch = rng.choice(len(X), size=batch_size, replace=False)  # a noisy estimate of it
            X_batch, y_batch = X[batch], y[batch]
        p, activations, masks = forward(params, X_batch, dropout, rng)
        grads = backward(params, p, y_batch, activations, masks)
        optimizer.step(params, grads)
    return log


# endregion


def main() -> None:
    X, y = toy_2d("moons", n=200, noise=0.1, seed=0)
    X, y = X.astype(np.float64), y.astype(np.float64)
    print("2-16-16-1 network on the moons dataset, 300 full-batch steps")
    for name, lr in {"sgd": 0.1, "momentum": 0.1, "adam": 0.01}.items():
        rng = seed_everything(0)
        params = init_mlp([2, 16, 16, 1], rng)
        log = train(params, OPTIMIZERS[name](lr), X, y, steps=300, rng=rng, log_every=100)
        print(f"  {name:9s} lr {lr:<5} loss " + " -> ".join(f"{v:.3f}" for v in log["train"]))


if __name__ == "__main__":
    main()
