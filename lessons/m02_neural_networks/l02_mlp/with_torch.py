"""The same MLP with PyTorch: autograd replaces our hand-written ``backward``.

uv run python -m lessons.m02_neural_networks.l02_mlp.with_torch
"""

from __future__ import annotations

import itertools

import numpy as np
import torch
from torch import nn

from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l02_mlp.mlp import Params, toy_dataset


# region: torch_mlp
def torch_mlp(sizes: list[int]) -> nn.Sequential:
    """sizes = [2, 4, 4, 1] gives Linear-Tanh-Linear-Tanh-Linear (the sigmoid lives in the loss)."""
    layers: list[nn.Module] = []
    for i, (n_in, n_out) in enumerate(itertools.pairwise(sizes)):
        layers.append(nn.Linear(n_in, n_out))
        if i < len(sizes) - 2:
            layers.append(nn.Tanh())
    return nn.Sequential(*layers)


def train_torch(model: nn.Module, X: torch.Tensor, y: torch.Tensor, lr: float, steps: int) -> float:
    optimizer = torch.optim.SGD(model.parameters(), lr=lr)
    loss_fn = nn.BCEWithLogitsLoss()  # sigmoid + cross-entropy in one numerically safe call
    for _ in range(steps):
        loss = loss_fn(model(X)[:, 0], y)  # forward
        optimizer.zero_grad()
        loss.backward()  # every gradient, computed for us
        optimizer.step()  # w -= lr * grad
    return loss_fn(model(X)[:, 0], y).item()


# endregion


def load_params(model: nn.Sequential, params: Params) -> nn.Sequential:
    """Copy NumPy weights into a ``torch_mlp`` of the same shape (used to compare the two)."""
    linears = [m for m in model if isinstance(m, nn.Linear)]
    with torch.no_grad():
        for linear, layer in zip(linears, params):
            linear.weight.copy_(torch.from_numpy(layer["W"]))
            linear.bias.copy_(torch.from_numpy(layer["b"]))
    return model


def main() -> None:
    seed_everything(0)
    X, y = toy_dataset("moons")
    model = torch_mlp([2, 4, 4, 1])
    loss = train_torch(
        model, torch.tensor(X, dtype=torch.float32), torch.tensor(y, dtype=torch.float32), 0.3, 3000
    )
    with torch.no_grad():
        p = torch.sigmoid(model(torch.tensor(X, dtype=torch.float32))[:, 0]).numpy()
    print(
        f"PyTorch MLP 2-4-4-1 on moons: loss {loss:.3f}, accuracy {np.mean((p >= 0.5) == (y == 1)):.1%}"
    )


if __name__ == "__main__":
    main()
