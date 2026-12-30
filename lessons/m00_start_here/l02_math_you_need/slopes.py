"""Slopes: which way is down, and how steep is it here?

Training a model is a walk downhill. The height is how wrong the model is, and the slope under
its feet says which way to step.

    uv run python -m lessons.m00_start_here.l02_math_you_need.slopes
"""

from __future__ import annotations

from collections.abc import Callable

START = 2.5
STEP_SIZE = 0.1


def valley(x: float) -> float:
    """The height of the ground at x. The lowest place is x = 0."""
    return x * x


# region: slope
def slope(f: Callable[[float], float], x: float, nudge: float = 0.001) -> float:
    """Look a little to both sides: how much does the height change for each unit of x?"""
    return (f(x + nudge) - f(x - nudge)) / (2 * nudge)


def step_down(f: Callable[[float], float], x: float, step_size: float = STEP_SIZE) -> float:
    """Move against the slope. A steeper slope gives a longer step."""
    return x - step_size * slope(f, x)


# endregion


def walk(f: Callable[[float], float], x: float, steps: int) -> list[float]:
    """The places you visit when you take `steps` steps down, the start included."""
    places = [x]
    for _ in range(steps):
        places.append(step_down(f, places[-1]))
    return places


def main() -> None:
    for k, x in enumerate(walk(valley, START, 10)):
        print(
            f"step {k:2d}: x = {x:5.2f}   height = {valley(x):5.2f}   slope = {slope(valley, x):5.2f}"
        )


if __name__ == "__main__":
    main()
