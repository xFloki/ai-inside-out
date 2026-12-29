"""Linear regression with one input, from scratch in NumPy.

The model, its loss and the gradients, in the order the page explains them, plus an exact answer:

1. ``predict``: the model, a straight line with two knobs, ``w`` and ``b``.
2. ``mse_loss``: one number that says how wrong the line is.
3. ``gradients``: which way to turn each knob to make that number smaller.
4. ``fit_closed_form``: the exact answer, to check gradient descent against.

``x`` and ``y`` are always 1-D arrays of shape ``(n,)``: ``n`` points, one input each.
"""

from __future__ import annotations

import numpy as np


# region: model
def predict(x: np.ndarray, w: float, b: float) -> np.ndarray:
    """The model: a straight line.

    ``w`` is its slope, ``b`` is its height at x = 0.
    """
    return w * x + b  # (n,)


# endregion


# region: loss
def mse_loss(x: np.ndarray, y: np.ndarray, w: float, b: float) -> float:
    """Mean squared error of the line on the points.

    The average squared vertical distance from the points to the line.
    """
    # (n,) positive where the line is above the point
    error = predict(x, w, b) - y
    return float(np.mean(error**2))


# endregion


# region: gradients
def gradients(
    x: np.ndarray,
    y: np.ndarray,
    w: float,
    b: float,
) -> tuple[float, float]:
    """Slope of the loss along each knob: ``(dL/dw, dL/db)``.

    The loss is mean(error²), and error = w·x + b - y, so the chain rule
    gives dL/dw = mean(2·error·x) and dL/db = mean(2·error).
    """
    error = predict(x, w, b) - y  # (n,)
    # For the same error, a point far from x = 0 pulls harder.
    grad_w = 2.0 * np.mean(error * x)
    # For the height only the error counts, not where the point is.
    grad_b = 2.0 * np.mean(error)
    return float(grad_w), float(grad_b)


# endregion


# region: closed_form
def fit_closed_form(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """The best ``(w, b)`` in one step, with no loop.

    Least squares for one input. Set both gradients to zero and solve:
    w = cov(x, y) / var(x), b = ȳ - w·x̄.
    """
    x_mean, y_mean = np.mean(x), np.mean(y)
    # How x and y move together, and how spread out x is.
    covariance = np.mean((x - x_mean) * (y - y_mean))
    variance = np.mean((x - x_mean) ** 2)
    w = covariance / variance
    # The best line passes through the point (x̄, ȳ).
    b = y_mean - w * x_mean
    return float(w), float(b)


# endregion
