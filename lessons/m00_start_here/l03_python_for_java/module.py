"""nn.Module and backward() on a model with one weight, small enough to check by hand.

uv run python -m lessons.m00_start_here.l03_python_for_java.module
"""

from __future__ import annotations

import torch
from torch import nn


# region: module
class Line(nn.Module):
    def __init__(self):
        super().__init__()
        self.w = nn.Parameter(torch.tensor(2.0))

    def forward(self, x):
        return self.w * x


# endregion


def one_step() -> dict[str, float]:
    # region: backward
    model = Line()
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01)

    loss = (model(3.0) - 10.0) ** 2  # (2 * 3 - 10)² = 16
    loss.backward()  # model.w.grad is now -24
    optimizer.step()  # w = 2 - 0.01 * (-24) = 2.24
    optimizer.zero_grad()  # clear .grad for the next step
    # endregion
    after = (model(3.0) - 10.0) ** 2
    return {"loss": loss.item(), "w": model.w.item(), "loss_after": after.item()}


def two_backwards() -> tuple[float, float]:
    """What .grad holds after one backward pass and after a second one without clearing."""
    model = Line()
    ((model(3.0) - 10.0) ** 2).backward()
    first = model.w.grad.item()
    ((model(3.0) - 10.0) ** 2).backward()
    return first, model.w.grad.item()


def main() -> None:
    step = one_step()
    print(f"loss {step['loss']:.2f}, w after one step {step['w']:.2f}, ", end="")
    print(f"loss with that w {step['loss_after']:.2f}")
    first, second = two_backwards()
    print(f"grad after one backward: {first:.0f}, after a second without zero_grad: {second:.0f}")


if __name__ == "__main__":
    main()
