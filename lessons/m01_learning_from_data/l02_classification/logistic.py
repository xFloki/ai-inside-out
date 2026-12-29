"""Logistic regression from scratch.

Linear regression predicts a number. A classifier has to answer a yes/no
question, so this model computes the same weighted sum, squashes it into a
probability with the sigmoid, and is trained with the cross-entropy loss.

    uv run python -m lessons.m01_learning_from_data.l02_classification.logistic
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from lessons.common.data import toy_2d
from lessons.common.seeds import seed_everything


# region: sigmoid
def sigmoid(z: np.ndarray) -> np.ndarray:
    """Squash any real number into the range (0, 1)."""
    return 1.0 / (1.0 + np.exp(-z))


# endregion


# region: predict
def logits(X: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:
    """The logit of every point: positive on one side of the boundary, negative on the
    other."""
    return X @ w + b  # (n,)


def predict_proba(X: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:
    """Probability that each point belongs to class 1."""
    return sigmoid(logits(X, w, b))  # (n,)


# endregion


# region: loss
def cross_entropy(p: np.ndarray, y: np.ndarray) -> float:
    """Average surprise: -log of the probability the model gave the true class."""
    p = np.clip(p, 1e-12, 1 - 1e-12)  # log(0) is -inf; keep it finite
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


# endregion


def cross_entropy_from_logits(z: np.ndarray, y: np.ndarray) -> float:
    """The same loss computed straight from the logits, which never overflows.

    log(1 + e^z) - y*z is algebraically equal to the formula in `cross_entropy`.
    Libraries compute the loss this way (PyTorch's `binary_cross_entropy_with_logits`).
    """
    return float(np.mean(np.logaddexp(0.0, z) - y * z))


# region: gradient
def gradients(
    X: np.ndarray,
    y: np.ndarray,
    p: np.ndarray,
) -> tuple[np.ndarray, float]:
    """Slope of the cross-entropy with respect to the weights and the bias."""
    error = p - y  # (n,) how far each probability is from its label
    grad_w = X.T @ error / len(y)  # (n_features,)
    grad_b = float(error.mean())
    return grad_w, grad_b


# endregion


def accuracy(p: np.ndarray, y: np.ndarray) -> float:
    """Fraction of points on the correct side of the 0.5 threshold."""
    return float(np.mean((p >= 0.5) == (y == 1)))


@dataclass
class Snapshot:
    """The model and its scores at one step of training."""

    step: int
    w: np.ndarray  # (n_features,)
    b: float
    loss: float
    accuracy: float


# region: train
def train(
    X: np.ndarray, y: np.ndarray, *, lr: float = 1.0, steps: int = 200
) -> tuple[np.ndarray, float, list[Snapshot]]:
    """Gradient descent from w = 0, b = 0. Returns the final model and every step."""
    w = np.zeros(X.shape[1])
    b = 0.0
    history = []
    for step in range(steps + 1):
        p = predict_proba(X, w, b)
        snapshot = Snapshot(step, w.copy(), b, cross_entropy(p, y), accuracy(p, y))
        history.append(snapshot)
        grad_w, grad_b = gradients(X, y, p)
        w = w - lr * grad_w
        b = b - lr * grad_b
    return history[-1].w, history[-1].b, history


# endregion


def boundary_points(w: np.ndarray, b: float, x_range: tuple[float, float] = (-1.5, 1.5)):
    """Two points of the line w·x + b = 0, for drawing it. None while the line is undefined."""
    if np.allclose(w, 0):
        return None
    x0, x1 = x_range
    if abs(w[1]) > abs(w[0]):  # closer to horizontal: solve for the vertical coordinate
        return [(x0, -(w[0] * x0 + b) / w[1]), (x1, -(w[0] * x1 + b) / w[1])]
    return [(-(w[1] * x0 + b) / w[0], x0), (-(w[1] * x1 + b) / w[0], x1)]


def main() -> None:
    seed_everything(0)
    for name in ("blobs", "moons", "circles"):
        X, y = toy_2d(name, n=120, seed=0)
        w, b, history = train(X, y, lr=1.0, steps=300)
        first, last = history[0], history[-1]
        print(
            f"{name:8s} loss {first.loss:.3f} -> {last.loss:.3f}   "
            f"accuracy {first.accuracy:.0%} -> {last.accuracy:.0%}   "
            f"w = [{w[0]:+.2f}, {w[1]:+.2f}], b = {b:+.2f}"
        )


if __name__ == "__main__":
    main()
