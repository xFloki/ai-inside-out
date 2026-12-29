"""Then for real: the same fit with scikit-learn and with PyTorch.

Both functions return ``(w, b)`` like ``fit_closed_form``, so you can compare the
three answers (the tests do).
"""

from __future__ import annotations

import numpy as np
import torch
from sklearn.linear_model import LinearRegression


# region: sklearn
def fit_sklearn(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Least squares solved exactly, like ``fit_closed_form``, for any number of inputs."""
    model = LinearRegression()
    model.fit(x.reshape(-1, 1), y)  # scikit-learn wants inputs of shape (n, n_features)
    return float(model.coef_[0]), float(model.intercept_)


# endregion


# region: pytorch
def fit_pytorch(
    x: np.ndarray, y: np.ndarray, *, lr: float = 0.1, steps: int = 200
) -> tuple[float, float]:
    """Gradient descent again, but autograd works out the gradients and the optimizer steps."""
    x_t = torch.tensor(x, dtype=torch.float32)  # (n,)
    y_t = torch.tensor(y, dtype=torch.float32)  # (n,)
    w = torch.zeros((), requires_grad=True)  # a scalar knob that remembers how it was used
    b = torch.zeros((), requires_grad=True)
    optimizer = torch.optim.SGD([w, b], lr=lr)
    for _ in range(steps):
        loss = ((w * x_t + b - y_t) ** 2).mean()  # the same mean squared error
        optimizer.zero_grad()  # forget the gradients of the previous step
        loss.backward()  # autograd fills w.grad and b.grad
        optimizer.step()  # w -= lr * w.grad, and the same for b
    return w.item(), b.item()


# endregion
