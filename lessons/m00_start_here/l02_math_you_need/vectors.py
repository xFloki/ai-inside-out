"""Vectors and the dot product.

A vector is a list of numbers. Everything a model handles (a word, an image, a user) becomes one,
and the dot product is how a model compares two of them.

    uv run python -m lessons.m00_start_here.l02_math_you_need.vectors
"""

from __future__ import annotations

import math

import numpy as np


# region: dot
def dot_by_hand(a, b) -> float:
    """Multiply matching entries and add everything up."""
    total = 0.0
    for a_i, b_i in zip(a, b):
        total += a_i * b_i
    return total


def dot(a: np.ndarray, b: np.ndarray) -> float:
    """The same thing in NumPy. `a @ b` is the operator form."""
    return float(a @ b)


# endregion


# region: length_and_angle
def norm(a: np.ndarray) -> float:
    """Length of a vector: the square root of its dot product with itself."""
    return math.sqrt(dot(a, a))


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Dot product of the two directions, ignoring length: 1 same way, 0 at right angles, -1 opposite."""
    return dot(a, b) / (norm(a) * norm(b))


def angle_degrees(a: np.ndarray, b: np.ndarray) -> float:
    """Angle between two vectors, from 0 to 180 degrees."""
    cosine = max(-1.0, min(1.0, cosine_similarity(a, b)))  # guard against 1.0000000002
    return math.degrees(math.acos(cosine))


# endregion


# region: projection
def project(a: np.ndarray, onto: np.ndarray) -> np.ndarray:
    """The shadow of `a` on the line through `onto`."""
    return dot(a, onto) / dot(onto, onto) * onto


# endregion


def main() -> None:
    a = np.array([3.0, 1.0])
    b = np.array([2.0, 2.0])
    print(f"a = {a}, b = {b}")
    print(f"a + b = {a + b}      2 * a = {2 * a}")
    print(f"a · b = 3*2 + 1*2 = {dot_by_hand(a, b):g}   (NumPy: {dot(a, b):g})")
    print(f"|a| = {norm(a):.3f}   |b| = {norm(b):.3f}")
    print(f"cosine similarity = {cosine_similarity(a, b):.3f}   angle = {angle_degrees(a, b):.1f}°")
    print(f"projection of a onto b = {project(a, b)}")


if __name__ == "__main__":
    main()
