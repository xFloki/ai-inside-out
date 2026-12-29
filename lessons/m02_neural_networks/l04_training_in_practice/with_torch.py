"""The same optimizers and schedule from PyTorch, which is what you will use in practice.

uv run python -m lessons.m02_neural_networks.l04_training_in_practice.with_torch
"""

from __future__ import annotations

import torch
from torch import nn

from lessons.common.data import toy_2d
from lessons.common.seeds import seed_everything

TORCH_OPTIMIZERS = {
    "sgd": lambda params, lr: torch.optim.SGD(params, lr=lr),
    "momentum": lambda params, lr: torch.optim.SGD(params, lr=lr, momentum=0.9),
    "rmsprop": lambda params, lr: torch.optim.RMSprop(params, lr=lr, alpha=0.99),
    "adam": lambda params, lr: torch.optim.Adam(params, lr=lr),
}


def ravine_path(name: str, lr: float, steps: int, steepness: float = 100.0) -> list[list[float]]:
    """Positions of a PyTorch optimizer on the ravine 0.5 * (x² + steepness * y²)."""
    point = torch.tensor([-2.0, 0.8], dtype=torch.float64, requires_grad=True)
    optimizer = TORCH_OPTIMIZERS[name]([point], lr)
    path = [point.tolist()]
    for _ in range(steps):
        loss = 0.5 * (point[0] ** 2 + steepness * point[1] ** 2)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        path.append(point.tolist())
    return path


# region: torch_training
def train(steps: int = 300) -> list[float]:
    """Everything from this lesson in one PyTorch training loop."""
    seed_everything(0)
    X, y = toy_2d("moons", n=256, noise=0.1, seed=0)
    X, y = torch.from_numpy(X), torch.from_numpy(y).float()
    X = (X - X.mean(0)) / X.std(0)  # normalize the inputs
    # PyTorch's default initialization is already scaled by 1 / sqrt(n_in).
    model = nn.Sequential(
        nn.Linear(2, 16),
        nn.ReLU(),
        nn.Dropout(0.1),
        nn.Linear(16, 16),
        nn.ReLU(),
        nn.Dropout(0.1),
        nn.Linear(16, 1),
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=steps)
    generator = torch.Generator().manual_seed(0)
    losses = []
    for _ in range(steps):
        batch = torch.randperm(len(X), generator=generator)[:32]  # a mini-batch
        logits = model(X[batch])[:, 0]
        loss = nn.functional.binary_cross_entropy_with_logits(logits, y[batch])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        scheduler.step()
        losses.append(loss.item())
    model.eval()  # switches dropout off for evaluation
    return losses


# endregion


def main() -> None:
    losses = train()
    print(
        f"mini-batch loss: {losses[0]:.3f} at step 0, {sum(losses[-20:]) / 20:.3f} over the last 20 steps"
    )
    for name, lr in {"sgd": 0.015, "momentum": 0.015, "rmsprop": 0.015, "adam": 0.1}.items():
        x, y = ravine_path(name, lr, steps=50)[-1]
        print(f"  {name:9s} on the ravine after 50 steps: ({x:+.4f}, {y:+.4f})")


if __name__ == "__main__":
    main()
