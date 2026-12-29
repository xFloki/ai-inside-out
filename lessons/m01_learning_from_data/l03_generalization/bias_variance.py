"""Bias and variance, measured by refitting one model on many versions of the training set.

With real data there is one training set. Here we know the pattern behind the data, so we can
replay the experiment: keep the same x positions, draw fresh noise, fit again, and watch how much
the curve moves.

    uv run python -m lessons.m01_learning_from_data.l03_generalization.bias_variance
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import make_rng
from lessons.m01_learning_from_data.l03_generalization.polyfit import (
    MAX_DEGREE,
    NOISE,
    design_matrix,
    fit_ridge,
    make_split,
    true_function,
)

N_REPLAYS = 200
NOISE_SEED = 1
GRID = np.linspace(-1.0, 1.0, 101)  # where the curves are compared


# region: replays
def replay_training_sets(x_train: np.ndarray, count: int = N_REPLAYS, seed: int = NOISE_SEED):
    """`count` training sets with the same x positions and freshly drawn noise. Shape (count, n)."""
    rng = make_rng(seed)
    noise = rng.normal(scale=NOISE, size=(count, len(x_train)))
    return true_function(x_train) + noise


# endregion


# region: decompose
def bias_variance(
    x_train: np.ndarray, y_replays: np.ndarray, degree: int, lam: float = 0.0
) -> dict[str, float]:
    """Split the expected squared error of a model family into bias², variance, noise."""
    Phi = design_matrix(GRID, degree)  # (grid, degree + 1)
    truth = true_function(GRID)  # (grid,)

    # One fitted curve per replay.
    curves = np.array([Phi @ fit_ridge(x_train, y, degree, lam) for y in y_replays])

    # The curve this family draws on average. The fit is linear in y, so averaging
    # the fits over every possible noise draw gives exactly the fit to the
    # noise-free targets.
    average_curve = Phi @ fit_ridge(x_train, true_function(x_train), degree, lam)

    # Bias²: how far the average curve is from the truth.
    bias_sq = float(np.mean((average_curve - truth) ** 2))
    # Variance: how far each fit is from the average curve.
    variance = float(np.mean((curves - average_curve) ** 2))
    return {
        "bias_sq": bias_sq,
        "variance": variance,
        "noise": NOISE**2,
        "expected_error": bias_sq + variance + NOISE**2,
    }


# endregion


def main() -> None:
    x_train = make_split().x_train
    y_replays = replay_training_sets(x_train)
    print(
        f"{N_REPLAYS} replays of a {len(x_train)}-point training set. Noise floor {NOISE**2:.4f}."
    )
    print("degree     bias²    variance   expected error")
    for degree in range(MAX_DEGREE + 1):
        parts = bias_variance(x_train, y_replays, degree)
        print(
            f"{degree:6d}   {parts['bias_sq']:7.4f}   {parts['variance']:9.4f}   "
            f"{parts['expected_error']:14.4f}"
        )


if __name__ == "__main__":
    main()
