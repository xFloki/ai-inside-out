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
    """Least squares solved exactly, like ``fit_closed_form``.

    The same call works for any number of inputs.
    """
    model = LinearRegression()
    # scikit-learn wants inputs of shape (n, n_features).
    model.fit(x.reshape(-1, 1), y)
    return float(model.coef_[0]), float(model.intercept_)


# endregion


# region: pytorch
def fit_pytorch(
    x: np.ndarray,
    y: np.ndarray,
    *,
    lr: float = 0.1,
    steps: int = 200,
) -> tuple[float, float]:
    """Gradient descent again, with PyTorch doing two of the jobs.

    Autograd works out the gradients and the optimizer takes the step.
    """
    x_t = torch.tensor(x, dtype=torch.float32)  # (n,)
    y_t = torch.tensor(y, dtype=torch.float32)  # (n,)
    # Scalar knobs that remember how they were used.
    w = torch.zeros((), requires_grad=True)
    b = torch.zeros((), requires_grad=True)
    optimizer = torch.optim.SGD([w, b], lr=lr)
    for _ in range(steps):
        # The same mean squared error.
        loss = ((w * x_t + b - y_t) ** 2).mean()
        optimizer.zero_grad()  # forget the gradients of the previous step
        loss.backward()  # autograd fills w.grad and b.grad
        optimizer.step()  # w -= lr * w.grad, and the same for b
    return w.item(), b.item()


# endregion
