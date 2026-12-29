"""Matrices as transformations.

A matrix is a machine that moves every point of space at once. Its columns say where the two
basis arrows (1, 0) and (0, 1) land; every other point follows.

    uv run python -m lessons.m00_start_here.l02_math_you_need.matrices
"""

from __future__ import annotations

import math

import numpy as np


# region: matvec
def apply(M: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Matrix times vector, written as the recipe it is: v[0] of column 0 plus v[1] of column 1."""
    return v[0] * M[:, 0] + v[1] * M[:, 1]  # identical to M @ v


def apply_to_points(M: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Transform many points at once. points: (n, 2) -> (n, 2)."""
    return points @ M.T


# endregion


# region: determinant
def determinant(M: np.ndarray) -> float:
    """How much the matrix scales areas. Negative means it also flips space over."""
    (a, b), (c, d) = M
    return float(a * d - b * c)


# endregion


# region: builders
def rotation(degrees: float) -> np.ndarray:
    t = math.radians(degrees)
    return np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])


def scaling(sx: float, sy: float) -> np.ndarray:
    return np.array([[sx, 0.0], [0.0, sy]])


def shear(k: float) -> np.ndarray:
    return np.array([[1.0, k], [0.0, 1.0]])


# endregion

# The presets of the playground on the lesson page: name -> (matrix, what it does).
PRESETS: dict[str, tuple[np.ndarray, str]] = {
    "identity": (np.eye(2), "Leaves every point where it is."),
    "scale": (scaling(2.0, 0.5), "Stretches x by 2 and squeezes y by half. Areas are unchanged."),
    "rotate": (
        rotation(45.0),
        "Turns everything 45° counterclockwise. Lengths and areas are kept.",
    ),
    "shear": (shear(1.0), "Slides each row sideways in proportion to its height."),
    "flip": (
        np.array([[0.0, 1.0], [1.0, 0.0]]),
        "Swaps x and y: a mirror on the diagonal. The determinant is negative.",
    ),
    "squash": (
        np.array([[1.0, 2.0], [0.5, 1.0]]),
        "Both columns point the same way, so the plane collapses onto a line. Determinant 0.",
    ),
}


def main() -> None:
    v = np.array([1.0, 2.0])
    for name, (M, description) in PRESETS.items():
        print(f"{name:9s} {M.round(3).tolist()}  det = {determinant(M):+.2f}")
        print(f"          {description}  It sends {v} to {apply(M, v).round(3)}.")

    # Doing one transformation after another is one matrix: the product.
    A, B = rotation(90.0), scaling(2.0, 1.0)
    print("\nRotate 90° then stretch x:", (B @ A).round(3).tolist())
    print("Stretch x then rotate 90°:", (A @ B).round(3).tolist(), " (the order matters)")


if __name__ == "__main__":
    main()
