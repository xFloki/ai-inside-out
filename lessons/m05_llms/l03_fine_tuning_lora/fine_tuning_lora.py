"""Fine-tuning and LoRA: the from-scratch implementation.

Full fine-tuning moves every parameter of a pretrained model. LoRA (low-rank adaptation) freezes
them all and learns the change of a few weight matrices as the product of two thin matrices:

    W = W0 + (alpha / r) · B A        W0: (d_out, d_in), frozen
                                      B:  (d_out, r),   trained, starts at zero
                                      A:  (r, d_in),    trained, starts small and random

Run the demo from the repository root:

    uv run python -m lessons.m05_llms.l03_fine_tuning_lora.fine_tuning_lora
"""

from __future__ import annotations

import math

import numpy as np
import torch
from torch import nn

from lessons.common.seeds import seed_everything

# ------------------------------------------------------------------ the idea, with NumPy

# The small example of the lesson: a 4 by 4 matrix and a rank-1 change to it.
SMALL_W0 = np.array(
    [
        [1.0, 0.0, 2.0, -1.0],
        [0.0, 1.0, -1.0, 0.0],
        [2.0, -1.0, 0.0, 1.0],
        [-1.0, 0.0, 1.0, 2.0],
    ]
)
SMALL_B = np.array([[1.0], [0.0], [-1.0], [2.0]])  # (4, 1): one column
SMALL_A = np.array([[2.0, 1.0, 0.0, -1.0]])  # (1, 4): one row
SMALL_X = np.array([1.0, 0.0, 2.0, 1.0])


# region: low_rank
def low_rank_update(B: np.ndarray, A: np.ndarray, alpha: float | None = None) -> np.ndarray:
    """The full-size change ``(alpha / r) · B A`` that two thin matrices stand for."""
    r = A.shape[0]
    scale = 1.0 if alpha is None else alpha / r
    return scale * (B @ A)  # (d_out, r) @ (r, d_in) -> (d_out, d_in)


def lora_param_count(d_in: int, d_out: int, r: int) -> int:
    """Numbers to train for one adapted matrix: A has r·d_in, B has d_out·r."""
    return r * (d_in + d_out)


def low_rank_approximation(delta: np.ndarray, r: int) -> np.ndarray:
    """The closest matrix of rank ``r`` to ``delta``: keep its ``r`` largest singular values."""
    U, S, Vt = np.linalg.svd(delta, full_matrices=False)
    return (U[:, :r] * S[:r]) @ Vt[:r]


# endregion


# -------------------------------------------------------------------- LoRA, with PyTorch


# region: lora_linear
class LoRALinear(nn.Module):
    """A frozen ``nn.Linear`` plus a trainable low-rank change to its weight matrix."""

    def __init__(self, base: nn.Linear, r: int, alpha: float) -> None:
        super().__init__()
        self.base = base
        for p in self.base.parameters():
            p.requires_grad = False  # W0 and its bias never move
        self.r = r
        self.scale = alpha / r
        # A starts small and random, B starts at zero: B A = 0, so the model starts unchanged.
        self.A = nn.Parameter(torch.randn(r, base.in_features) / math.sqrt(base.in_features))
        self.B = nn.Parameter(torch.zeros(base.out_features, r))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (..., d_in). Down to r numbers with A, back up to d_out with B.
        update = (x @ self.A.T) @ self.B.T  # (..., r) -> (..., d_out)
        return self.base(x) + self.scale * update

    # endregion
    # region: lora_merge
    def delta(self) -> torch.Tensor:
        """The change to the weight matrix, at full size: ``(alpha / r) · B A``."""
        return self.scale * (self.B @ self.A)  # (d_out, d_in)

    @torch.no_grad()
    def merge(self) -> nn.Linear:
        """A plain ``nn.Linear`` with the change folded in: ``W0 + (alpha / r) · B A``."""
        merged = nn.Linear(
            self.base.in_features, self.base.out_features, self.base.bias is not None
        )
        merged.weight.copy_(self.base.weight + self.delta())
        if self.base.bias is not None:
            merged.bias.copy_(self.base.bias)
        return merged


# endregion


# region: add_lora
def add_lora(
    model: nn.Module, r: int, alpha: float, targets: tuple[str, ...] = ("query", "value")
) -> nn.Module:
    """Freeze every parameter of ``model`` and wrap the linear layers named in ``targets``."""
    for p in model.parameters():
        p.requires_grad = False
    for parent in list(model.modules()):
        for name, child in list(parent.named_children()):
            if name in targets and isinstance(child, nn.Linear):
                setattr(parent, name, LoRALinear(child, r, alpha))
    return model


def count_trainable(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


# endregion


# region: merge_remove
def _replace_lora(model: nn.Module, replacement) -> nn.Module:
    for parent in list(model.modules()):
        for name, child in list(parent.named_children()):
            if isinstance(child, LoRALinear):
                setattr(parent, name, replacement(child))
    return model


def merge_lora(model: nn.Module) -> nn.Module:
    """Fold every adapter into its matrix. Same outputs, no extra work at inference."""
    return _replace_lora(model, lambda layer: layer.merge())


def remove_lora(model: nn.Module) -> nn.Module:
    """Drop every adapter. W0 was never touched, so this is the pretrained model again."""
    return _replace_lora(model, lambda layer: layer.base)


# endregion


def lora_layers(model: nn.Module) -> dict[str, LoRALinear]:
    return {name: m for name, m in model.named_modules() if isinstance(m, LoRALinear)}


# ---------------------------------------------------------------------------------- demo


def main() -> None:
    seed_everything(0)
    np.set_printoptions(precision=3, suppress=True)

    print("A 4 by 4 matrix has 16 parameters. A rank-1 change needs 4 + 4 = 8:")
    delta = low_rank_update(SMALL_B, SMALL_A)
    print("B (4 by 1):", SMALL_B.ravel(), " A (1 by 4):", SMALL_A.ravel())
    print("B A =")
    print(delta)
    print("rank of B A:", np.linalg.matrix_rank(delta))
    print("x =", SMALL_X, " A x =", SMALL_A @ SMALL_X, " B (A x) =", SMALL_B @ (SMALL_A @ SMALL_X))
    print("W0 x =", SMALL_W0 @ SMALL_X, " (W0 + B A) x =", (SMALL_W0 + delta) @ SMALL_X)

    print("\nParameters to train for one 4096 by 4096 matrix (the width of a 7B-parameter LLM):")
    full = 4096 * 4096
    for r in (1, 4, 8, 16, 64):
        n = lora_param_count(4096, 4096, r)
        print(f"  rank {r:>2}: {n:>9,}  ({100 * n / full:.2f}% of {full:,})")

    print("\nLoRA on a linear layer of 64 inputs and 64 outputs, rank 4, alpha 8:")
    layer = LoRALinear(nn.Linear(64, 64), r=4, alpha=8)
    x = torch.randn(3, 64)
    same = torch.equal(layer(x), layer.base(x))
    print("  output equals the frozen layer's before training:", same)
    print("  trainable:", count_trainable(layer), "of", sum(p.numel() for p in layer.parameters()))
    with torch.no_grad():
        layer.B.normal_()  # stand in for training
    diff = (layer.merge()(x) - layer(x)).abs().max().item()
    print(f"  after a change to B, merged layer differs from the adapter by at most {diff:.1e}")
    print("  rank of the change:", torch.linalg.matrix_rank(layer.delta()).item())


if __name__ == "__main__":
    main()
