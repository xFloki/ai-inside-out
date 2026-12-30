"""The same four tools with the libraries the rest of the course uses.

    uv run python -m lessons.m00_start_here.l04_math_in_depth.with_libraries

NumPy does the linear algebra in one operator, and PyTorch finds derivatives by itself.
"""

from __future__ import annotations

import numpy as np
import torch


# region: numpy
def linear_algebra_in_numpy() -> dict[str, object]:
    """Dot product, matrix times vector, determinant (NumPy) and softmax (PyTorch)."""
    a = np.array([3.0, 1.0])
    b = np.array([1.0, 3.0])
    shear = np.array([[1.0, 1.0], [0.0, 1.0]])
    logits = np.array([2.0, 1.0, 0.5, -1.0])
    return {
        "dot": a @ b,  # 6.0
        # 0.6
        "cosine": a @ b / (np.linalg.norm(a) * np.linalg.norm(b)),
        "transformed": shear @ np.array([1.0, 2.0]),  # [3. 2.]
        "determinant": np.linalg.det(shear),  # 1.0
        # Never overflows, however large the logits.
        "probs": torch.softmax(torch.tensor(logits), dim=0).numpy(),
    }


# endregion


# region: autograd
def derivatives_in_pytorch() -> tuple[float, list[float]]:
    """PyTorch records every operation and works out exact derivatives from the record."""
    x = torch.tensor(1.0, requires_grad=True)
    y = x**2
    y.backward()  # fills x.grad with dy/dx
    slope = x.grad.item()  # 2.0

    point = torch.tensor([3.0, 0.0], requires_grad=True)
    bowl = (point[0] - 1) ** 2 + 2 * (point[1] + 2) ** 2
    bowl.backward()
    return slope, point.grad.tolist()  # [4.0, 8.0]


# endregion


def main() -> None:
    for name, value in linear_algebra_in_numpy().items():
        print(f"{name:12s} {np.round(value, 3)}")
    slope, gradient = derivatives_in_pytorch()
    print(f"\nslope of x² at 1 from autograd: {slope:g}")
    print(f"gradient of the bowl at (3, 0) from autograd: {gradient}")


if __name__ == "__main__":
    main()
