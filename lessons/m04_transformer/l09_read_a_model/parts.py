"""The two parts that changed in every block since GPT-2: the normalization and the MLP."""

from __future__ import annotations

import torch
from torch import nn


# region: rmsnorm
class RMSNorm(nn.Module):
    """Divide a vector by its typical size, then scale each dimension. No mean, no bias."""

    def __init__(self, d_model: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.scale = nn.Parameter(torch.ones(d_model))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        size = (x.pow(2).mean(-1, keepdim=True) + self.eps).sqrt()
        return self.scale * x / size


# endregion


# region: swiglu
class SwiGLU(nn.Module):
    """An MLP with a gate: one half decides how much of the other half passes."""

    def __init__(self, d_model: int, d_hidden: int) -> None:
        super().__init__()
        self.gate = nn.Linear(d_model, d_hidden, bias=False)
        self.up = nn.Linear(d_model, d_hidden, bias=False)
        self.down = nn.Linear(d_hidden, d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.down(nn.functional.silu(self.gate(x)) * self.up(x))


# endregion
