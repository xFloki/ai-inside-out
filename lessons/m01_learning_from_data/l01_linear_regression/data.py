"""The toy dataset: points scattered around a line whose slope and height you know."""

from __future__ import annotations

import numpy as np


def make_dataset(
    rng: np.random.Generator,
    n: int = 20,
    true_w: float = 0.8,
    true_b: float = 0.5,
    noise: float = 0.4,
) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(x, y)``: ``n`` points on the line y = true_w·x + true_b, shaken vertically.

    Because you know the line that made the data, you can check what the model
    recovers. It will not find exactly 0.8 and 0.5: with 20 noisy points, the
    line that fits them best is a little different from the line that made them.
    """
    x = rng.uniform(-2.0, 2.0, size=n)  # (n,)
    y = true_w * x + true_b + rng.normal(0.0, noise, size=n)  # (n,)
    return x, y
