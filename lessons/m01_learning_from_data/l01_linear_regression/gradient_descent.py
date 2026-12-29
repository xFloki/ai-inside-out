"""Gradient descent on the line's two knobs, and the largest learning rate that still works."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from lessons.m01_learning_from_data.l01_linear_regression.linear_regression import (
    gradients,
    mse_loss,
)


@dataclass
class History:
    """Everything one run visited. Index 0 is the start, index ``k`` is the state after ``k`` steps."""

    w: np.ndarray  # (steps + 1,)
    b: np.ndarray  # (steps + 1,)
    loss: np.ndarray  # (steps + 1,)


@np.errstate(over="ignore", invalid="ignore")  # let a diverging run overflow without warnings
def gradient_descent(
    x: np.ndarray, y: np.ndarray, *, w0: float, b0: float, lr: float, steps: int
) -> History:
    """Start at ``(w0, b0)`` and take ``steps`` steps downhill, each of size ``lr`` times the gradient.

    A learning rate that is too large does not raise an error. The values grow
    without bound instead, first to huge numbers, then to ``inf`` and ``nan``,
    and the history records them, because seeing that happen is part of the lesson.
    """
    w, b = float(w0), float(b0)
    ws, bs, losses = [w], [b], [mse_loss(x, y, w, b)]
    # region: gradient_descent
    for _ in range(steps):
        # Which way is uphill, and how steep.
        grad_w, grad_b = gradients(x, y, w, b)
        # Step the other way.
        w = w - lr * grad_w
        b = b - lr * grad_b
        ws.append(w)
        bs.append(b)
        losses.append(mse_loss(x, y, w, b))
    # endregion
    return History(w=np.array(ws), b=np.array(bs), loss=np.array(losses))


def stable_learning_rate_limit(x: np.ndarray) -> float:
    """The largest learning rate for which gradient descent on this loss still converges.

    The loss is a bowl whose curvature is its Hessian, and one step multiplies the
    distance to the minimum along each of the bowl's axes by ``1 - lr·λ``, where λ
    is the curvature along that axis. The steepest axis (``λ_max``) breaks first:
    once ``lr`` exceeds ``2 / λ_max`` that factor is below -1 and every step lands
    farther away than the last.
    """
    hessian = np.array(
        [
            [2.0 * np.mean(x**2), 2.0 * np.mean(x)],
            [2.0 * np.mean(x), 2.0],
        ]
    )  # (2, 2) second derivatives of the loss in (w, b); it depends on x only, not on y
    lambda_max = np.linalg.eigvalsh(hessian).max()
    return float(2.0 / lambda_max)
