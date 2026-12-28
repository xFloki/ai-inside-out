"""The same neuron with PyTorch, the way you will meet it in real code.

uv run python -m lessons.m02_neural_networks.l01_neuron.with_torch
"""

from __future__ import annotations

import numpy as np
import torch
from torch import nn


# region: torch_neuron
def torch_neuron(w: np.ndarray, b: float) -> nn.Module:
    """One sigmoid neuron as a PyTorch module, loaded with our weights."""
    layer = nn.Linear(in_features=len(w), out_features=1)  # the weighted sum
    with torch.no_grad():
        layer.weight.copy_(torch.tensor(w, dtype=torch.float32).reshape(1, -1))
        layer.bias.fill_(b)
    return nn.Sequential(layer, nn.Sigmoid())  # ...then the activation


# endregion


def main() -> None:
    model = torch_neuron(np.array([0.5, -1.0]), 1.0)
    x = torch.tensor([[2.0, 3.0]])  # (batch=1, n_inputs=2)
    print(f"sigmoid neuron on x = [2, 3]: {model(x).item():.4f}")


if __name__ == "__main__":
    main()
