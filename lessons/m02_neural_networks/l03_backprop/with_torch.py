"""The same computations with PyTorch's autograd, the engine you will use in practice.

uv run python -m lessons.m02_neural_networks.l03_backprop.with_torch
"""

from __future__ import annotations

import torch


# region: torch_autograd
def parameter(value: float) -> torch.Tensor:
    """A number PyTorch should compute a gradient for."""
    return torch.tensor(value, dtype=torch.float64, requires_grad=True)


def neuron_gradients(x1=2.0, x2=3.0, w1=0.5, w2=-1.0, b=1.0, y=1.0) -> dict[str, float]:
    """Gradients of (tanh(x1*w1 + x2*w2 + b) - y)² for w1, w2 and b."""
    w1, w2, b = parameter(w1), parameter(w2), parameter(b)
    z = x1 * w1 + x2 * w2 + b  # PyTorch records the graph as it goes
    loss = (torch.tanh(z) - y) ** 2
    loss.backward()  # ...and walks it backward
    return {
        "loss": loss.item(),
        "w1": w1.grad.item(),
        "w2": w2.grad.item(),
        "b": b.grad.item(),
    }


# endregion


def main() -> None:
    for name, value in neuron_gradients().items():
        print(f"{name:>4s}: {value:+.4f}")


if __name__ == "__main__":
    main()
