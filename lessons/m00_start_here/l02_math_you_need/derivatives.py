"""Derivatives as slopes.

The derivative of a function at a point answers one question: if the input moves a tiny bit,
how much does the output move, and in which direction? Training a model asks that question
about the loss, for every weight.

    uv run python -m lessons.m00_start_here.l02_math_you_need.derivatives
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np


def curve(x):
    """The example curve of the lesson page, shaped like the simplest loss: f(x) = x²."""
    return x**2


def curve_derivative(x):
    """Its exact derivative, from the power rule: f'(x) = 2x."""
    return 2 * x


# region: slope
def secant_slope(f: Callable, x: float, h: float) -> float:
    """Slope of the straight line through the curve at x and at x + h: rise over run."""
    return (f(x + h) - f(x)) / h


def numerical_derivative(f: Callable, x: float, h: float = 1e-5) -> float:
    """The slope at x itself: step a little to both sides and divide the rise by the run."""
    return (f(x + h) - f(x - h)) / (2 * h)


# endregion


# region: gradient
def numerical_gradient(f: Callable, point: np.ndarray, h: float = 1e-5) -> np.ndarray:
    """One derivative per input, each measured while the other inputs stay still."""
    gradient = np.zeros_like(point, dtype=float)
    for i in range(len(point)):
        step = np.zeros_like(point, dtype=float)
        step[i] = h
        gradient[i] = (f(point + step) - f(point - step)) / (2 * h)
    return gradient


# endregion


def bowl(point: np.ndarray) -> float:
    """A function of two inputs shaped like a bowl, lowest at (1, -2)."""
    x, y = point
    return (x - 1) ** 2 + 2 * (y + 2) ** 2


def main() -> None:
    x = 1.0
    print(f"f(x) = x² at x = {x:g}. Exact slope: {curve_derivative(x):g}")
    for h in (1.0, 0.5, 0.1, 0.01, 0.001):
        print(f"  slope of the line through x and x + {h:<5g}: {secant_slope(curve, x, h):.4f}")
    print(f"  numerical derivative: {numerical_derivative(curve, x):.6f}")

    point = np.array([3.0, 0.0])
    gradient = numerical_gradient(bowl, point)
    print(f"\nbowl({point[0]:g}, {point[1]:g}) = {bowl(point):g}, gradient = {gradient.round(4)}")
    downhill = point - 0.1 * gradient
    print(
        f"one small step against the gradient -> {downhill.round(3)}, bowl = {bowl(downhill):.3f}"
    )


if __name__ == "__main__":
    main()
