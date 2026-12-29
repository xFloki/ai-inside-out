"""Write the data the generalization page shows.

    uv run python -m lessons.m01_learning_from_data.l03_generalization.export

Files written to web/public/data/m01_learning_from_data/l03_generalization/:

* dataset.json: the train, validation and test points and the true function.
* fits.json: the fitted weights and the train and validation error for every degree and every
  regularization strength, plus the model selected on validation and its test error.
* bias_variance.json: bias², variance and noise for every degree and strength, the weights of
  the average curve, and the weights fitted on eight replays of the training set (same x,
  fresh noise).
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m01_learning_from_data.l03_generalization.bias_variance import (
    GRID,
    N_REPLAYS,
    NOISE_SEED,
    bias_variance,
    replay_training_sets,
)
from lessons.m01_learning_from_data.l03_generalization.polyfit import (
    DATA_SEED,
    MAX_DEGREE,
    NOISE,
    fit_ridge,
    make_split,
    mse,
    select_model,
    true_function,
)

LESSON = "m01_learning_from_data/l03_generalization"
LAMS = (0.0, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0)
DEGREES = tuple(range(MAX_DEGREE + 1))
N_SHOWN_REPLAYS = 8
# Weights of high-degree fits are large numbers that nearly cancel, so they keep 12 digits.
WEIGHT_DIGITS = 12


def build_dataset() -> dict:
    split = make_split()
    return {
        "noise": NOISE,
        "train": {"x": split.x_train, "y": split.y_train},
        "val": {"x": split.x_val, "y": split.y_val},
        "test": {"x": split.x_test, "y": split.y_test},
        "truth": {"x": GRID, "y": true_function(GRID)},
    }


def build_fits() -> dict:
    """weights[i][d], train_mse[i][d] and val_mse[i][d] for LAMS[i] and degree d."""
    split = make_split()
    weights, train_mse, val_mse, max_abs_weight = [], [], [], []
    for lam in LAMS:
        fits = [fit_ridge(split.x_train, split.y_train, degree, lam) for degree in DEGREES]
        weights.append(fits)
        train_mse.append([mse(split.x_train, split.y_train, w) for w in fits])
        val_mse.append([mse(split.x_val, split.y_val, w) for w in fits])
        max_abs_weight.append([float(np.abs(w).max()) for w in fits])
    best = select_model(split, LAMS)
    return {
        "lams": LAMS,
        "degrees": DEGREES,
        "weights": weights,
        "train_mse": train_mse,
        "val_mse": val_mse,
        "max_abs_weight": max_abs_weight,
        "selected": {
            "degree": best["degree"],
            "lam_index": LAMS.index(best["lam"]),
            "val_mse": best["val_error"],
            "test_mse": best["test_error"],
        },
    }


def build_bias_variance() -> dict:
    """bias_sq[i][d], variance[i][d], average_weights[i][d] and replay weights[r][i][d]."""
    x_train = make_split().x_train
    y_replays = replay_training_sets(x_train)
    bias_sq, variance = [], []
    for lam in LAMS:
        parts = [bias_variance(x_train, y_replays, degree, lam) for degree in DEGREES]
        bias_sq.append([p["bias_sq"] for p in parts])
        variance.append([p["variance"] for p in parts])
    shown = y_replays[:N_SHOWN_REPLAYS]
    return {
        "n_replays": N_REPLAYS,
        "noise_variance": NOISE**2,
        "bias_sq": bias_sq,
        "variance": variance,
        # The curve the family draws on average: the fit to the noise-free targets.
        "average_weights": [
            [fit_ridge(x_train, true_function(x_train), degree, lam) for degree in DEGREES]
            for lam in LAMS
        ],
        "replays": {
            "y": shown,
            "weights": [
                [[fit_ridge(x_train, y, degree, lam) for degree in DEGREES] for lam in LAMS]
                for y in shown
            ],
        },
    }


def main() -> None:
    seed_everything(DATA_SEED)
    write_json(LESSON, "dataset", build_dataset(), seed=DATA_SEED, digits=5)
    write_json(LESSON, "fits", build_fits(), seed=DATA_SEED, digits=WEIGHT_DIGITS)
    write_json(
        LESSON,
        "bias_variance",
        build_bias_variance(),
        seed=DATA_SEED,
        digits=WEIGHT_DIGITS,
        meta={"noise_seed": NOISE_SEED},
    )
    print(f"Wrote dataset.json, fits.json and bias_variance.json for {LESSON}")


if __name__ == "__main__":
    main()
