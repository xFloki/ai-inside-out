"""The same round trip with PyTorch.

    uv run python -m lessons.m05_llms.l06_efficient_inference.with_torch

PyTorch calls the quantize-then-restore round trip "fake quantization", because the
result is stored as floats again. It is what quantization-aware training runs in
every forward pass.
"""

from __future__ import annotations

import numpy as np
import torch

from lessons.m05_llms.l06_efficient_inference.quantize import round_trip


# region: torch
def round_trip_with_torch(w: np.ndarray, bits: int = 8) -> np.ndarray:
    """Quantize a whole tensor to ``bits`` and restore it, done by PyTorch."""
    q_max = 2 ** (bits - 1) - 1
    scale = float(np.abs(w).max()) / q_max
    restored = torch.fake_quantize_per_tensor_affine(
        torch.from_numpy(w), scale, 0, quant_min=-q_max, quant_max=q_max
    )
    return restored.numpy()


# endregion


def main() -> None:
    w = np.array([[0.12, -0.5, 0.33, 0.9]], dtype=np.float32)
    theirs = round_trip_with_torch(w, bits=3)
    ours = round_trip(w, bits=3)
    print(f"weights   {w[0]}")
    print(f"PyTorch   {np.round(theirs[0], 4)}")
    print(f"ours      {np.round(ours[0], 4)}")
    print(f"same      {bool(np.allclose(theirs, ours, atol=1e-6))}")


if __name__ == "__main__":
    main()
