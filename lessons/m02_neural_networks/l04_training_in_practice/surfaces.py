"""Loss surfaces with two parameters, small enough to draw, for racing optimizers on.

Three are formulas, each built to show one difficulty of real loss surfaces.
The other two are a real training problem, before and after standardizing its
input: fitting a line to 64 points, where the gradient can be computed from all the points or from a random mini-batch.

    uv run python -m lessons.m02_neural_networks.l04_training_in_practice.surfaces
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from lessons.common.seeds import make_rng
from lessons.m02_neural_networks.l04_training_in_practice.optimizers import (
    ADAPTIVE,
    OPTIMIZERS,
    cosine_schedule,
)

Point = np.ndarray  # (2,)
RACERS = ("sgd", "momentum", "adam")
STEPS = 150


@dataclass(frozen=True)
class Surface:
    name: str
    title: str
    loss: Callable[[Point], float]
    grad: Callable[[Point], Point]
    domain: tuple[tuple[float, float], tuple[float, float]]  # ((x_min, x_max), (y_min, y_max))
    start: tuple[float, float]
    minima: tuple[tuple[float, float], ...]
    lr: float  # default learning rate for SGD and momentum
    lr_adaptive: float  # default learning rate for Adam


# region: surfaces
RAVINE_STEEPNESS = 100.0


def ravine_loss(p: Point) -> float:
    """A valley 100 times steeper across (y) than along (x). Minimum at (0, 0)."""
    return 0.5 * (p[0] ** 2 + RAVINE_STEEPNESS * p[1] ** 2)


def ravine_grad(p: Point) -> Point:
    return np.array([p[0], RAVINE_STEEPNESS * p[1]])


def saddle_loss(p: Point) -> float:
    """Flat at (0, 0): downhill along x leads to a point where the only way on is sideways.

    Minima at (0, 1) and (0, -1), a saddle point at (0, 0).
    """
    return 0.5 * p[0] ** 2 + 0.25 * p[1] ** 4 - 0.5 * p[1] ** 2 + 0.25


def saddle_grad(p: Point) -> Point:
    return np.array([p[0], p[1] ** 3 - p[1]])


def banana_loss(p: Point) -> float:
    """A curved valley (the Rosenbrock function with a gentler wall). Minimum at (1, 1)."""
    return (1 - p[0]) ** 2 + 10.0 * (p[1] - p[0] ** 2) ** 2


def banana_grad(p: Point) -> Point:
    dx = -2 * (1 - p[0]) - 40.0 * p[0] * (p[1] - p[0] ** 2)
    dy = 20.0 * (p[1] - p[0] ** 2)
    return np.array([dx, dy])


# endregion


# region: regression
N_POINTS = 64
TRUE_SLOPE, TRUE_INTERCEPT = 1.5, -1.0


def regression_data(standardize: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """64 points near the line y = 1.5 x - 1, with x between 0 and 4.

    With `standardize`, x is shifted and scaled to mean 0 and standard deviation 1.
    """
    rng = make_rng(0)
    x = rng.uniform(0.0, 4.0, size=N_POINTS)
    y = TRUE_SLOPE * x + TRUE_INTERCEPT + rng.normal(scale=0.5, size=N_POINTS)
    if standardize:
        x = (x - x.mean()) / x.std()
    return x, y


def regression_loss(p: Point, x: np.ndarray, y: np.ndarray) -> float:
    """Half the mean squared error of the line y = w x + b, with p = (w, b)."""
    return 0.5 * float(np.mean((p[0] * x + p[1] - y) ** 2))


def regression_grad(
    p: Point, x: np.ndarray, y: np.ndarray, batch: np.ndarray | None = None
) -> Point:
    """Gradient from all the points, or only from the points whose indices are in `batch`."""
    if batch is not None:
        x, y = x[batch], y[batch]
    error = p[0] * x + p[1] - y  # (n,)
    return np.array([np.mean(error * x), np.mean(error)])


# endregion


def regression_minimum(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """The best line in closed form (least squares)."""
    w = float(np.cov(x, y, bias=True)[0, 1] / np.var(x))
    return w, float(y.mean() - w * x.mean())


def _regression_surface(standardize: bool) -> Surface:
    x, y = regression_data(standardize)
    return Surface(
        name="regression_standardized" if standardize else "regression",
        title="Line fit, standardized x" if standardize else "Line fit",
        loss=lambda p: regression_loss(p, x, y),
        grad=lambda p: regression_grad(p, x, y),
        domain=((-1.0, 4.0), (-1.0, 4.0)) if standardize else ((-0.5, 3.0), (-4.0, 3.0)),
        start=(0.0, 0.0) if standardize else (0.0, 2.0),
        minima=(regression_minimum(x, y),),
        lr=0.1,
        lr_adaptive=0.1,
    )


SURFACES: dict[str, Surface] = {
    s.name: s
    for s in (
        Surface(
            "ravine", "Ravine", ravine_loss, ravine_grad,
            domain=((-2.5, 2.5), (-1.0, 1.0)), start=(-2.0, 0.8), minima=((0.0, 0.0),),
            lr=0.015, lr_adaptive=0.1,
        ),
        Surface(
            "saddle", "Saddle", saddle_loss, saddle_grad,
            domain=((-2.5, 2.5), (-1.75, 1.75)), start=(-2.0, 0.001), minima=((0.0, 1.0), (0.0, -1.0)),
            lr=0.1, lr_adaptive=0.05,
        ),
        Surface(
            "banana", "Curved valley", banana_loss, banana_grad,
            domain=((-2.0, 2.0), (-1.0, 3.0)), start=(-1.2, 1.0), minima=((1.0, 1.0),),
            lr=0.01, lr_adaptive=0.2,
        ),
        _regression_surface(standardize=False),
        _regression_surface(standardize=True),
    )
}  # fmt: skip


# region: race
def race(
    surface: Surface,
    optimizer_name: str,
    lr: float,
    start: tuple[float, float] | None = None,
    steps: int = STEPS,
    decay: bool = False,
    batches: np.ndarray | None = None,
) -> np.ndarray:
    """Run one optimizer on one surface. Returns every position visited: (steps + 1, 2).

    `decay` lowers the learning rate along a cosine curve. `batches`, for the
    line fit only, is an array (steps, batch_size) of point indices: step t then
    uses the gradient of those points alone, as mini-batch training does.
    """
    point = np.array(surface.start if start is None else start, dtype=np.float64)
    optimizer = OPTIMIZERS[optimizer_name](lr)
    path = [point.copy()]
    if batches is not None:
        x, y = regression_data(standardize=surface.name.endswith("standardized"))
    for step in range(steps):
        if decay:
            optimizer.lr = cosine_schedule(step, steps, lr)
        if batches is None:
            grad = surface.grad(point)
        else:
            grad = regression_grad(point, x, y, batches[step])
        optimizer.step([point], [grad])
        path.append(point.copy())
    return np.array(path)


# endregion


def default_lr(surface: Surface, optimizer_name: str) -> float:
    return surface.lr_adaptive if optimizer_name in ADAPTIVE else surface.lr


def steps_to_reach(surface: Surface, path: np.ndarray, threshold: float = 0.01) -> int | None:
    """First step from which the loss stays within `threshold` of the lowest minimum, or None."""
    floor = min(surface.loss(np.array(m)) for m in surface.minima)
    reached = None
    for step, point in enumerate(path):
        if np.all(np.isfinite(point)) and surface.loss(point) - floor < threshold:
            if reached is None:
                reached = step
        else:
            reached = None  # it left again: an overshoot does not count as arriving
    return reached


def main() -> None:
    print(f"steps until the loss stays within 0.01 of the minimum (out of {STEPS})")
    print(f"{'surface':26s}" + "".join(f"{name:>10s}" for name in RACERS))
    for surface in SURFACES.values():
        cells = []
        for name in RACERS:
            reached = steps_to_reach(surface, race(surface, name, default_lr(surface, name)))
            cells.append(f"{'never' if reached is None else reached:>10}")
        print(f"{surface.title:26s}" + "".join(cells))


if __name__ == "__main__":
    main()
