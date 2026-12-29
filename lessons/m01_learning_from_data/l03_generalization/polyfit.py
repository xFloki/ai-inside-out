"""Polynomial regression with a validation set and ridge regularization, from scratch.

The data are noisy samples of a sine wave. A polynomial of degree d has d + 1 weights; the more
weights, the closer the curve can get to the training points, and at some point it starts
fitting their noise. A validation set that the fit never saw shows where that happens.

    uv run python -m lessons.m01_learning_from_data.l03_generalization.polyfit
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from lessons.common.seeds import make_rng

NOISE = 0.25  # standard deviation of the noise added to every y
N_PER_SPLIT = 15  # points in each of train, validation and test
MAX_DEGREE = 14  # degree 14 has 15 weights: one per training point
# Seed 154 gives a validation curve with the textbook U shape. Any seed tells the same story;
# with only 15 validation points some curves are bumpier (try a few in `main`).
DATA_SEED = 154


# region: data
def true_function(x: np.ndarray) -> np.ndarray:
    """The pattern behind the data. A real project never gets to see this."""
    return np.sin(np.pi * x)


def sample(rng: np.random.Generator, n: int) -> tuple[np.ndarray, np.ndarray]:
    """n noisy observations of the pattern, with x spread over [-1, 1]."""
    x = rng.uniform(-1.0, 1.0, size=n)  # (n,)
    y = true_function(x) + rng.normal(scale=NOISE, size=n)  # (n,)
    return x, y


@dataclass
class Split:
    """One dataset cut into the three parts every project needs."""

    x_train: np.ndarray
    y_train: np.ndarray
    x_val: np.ndarray
    y_val: np.ndarray
    x_test: np.ndarray
    y_test: np.ndarray


def make_split(seed: int = DATA_SEED, n: int = N_PER_SPLIT) -> Split:
    """Draw 3n points and deal them into train, validation and test."""
    x, y = sample(make_rng(seed), 3 * n)
    return Split(x[:n], y[:n], x[n : 2 * n], y[n : 2 * n], x[2 * n :], y[2 * n :])


# endregion


# region: features
def design_matrix(x: np.ndarray, degree: int) -> np.ndarray:
    """One column per power of x: 1, x, x², ..., x^degree."""
    return np.vander(x, degree + 1, increasing=True)  # (n, degree + 1)


def predict(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Evaluate the polynomial with weights w at every x."""
    return design_matrix(x, len(w) - 1) @ w  # (n,)


# endregion


# region: fit
def fit_ridge(
    x: np.ndarray,
    y: np.ndarray,
    degree: int,
    lam: float = 0.0,
) -> np.ndarray:
    """Weights that minimize  sum (prediction - y)²  +  lam * sum w_j²  (j >= 1).

    lam = 0 is plain least squares. The intercept w_0 is not penalized.

    The model is linear in its weights, so the best weights can be computed directly,
    with no gradient descent: `np.linalg.lstsq` does that. The penalty is the same as
    fitting extra made-up points, one per weight, asking that sqrt(lam) * w_j be 0.
    Writing it that way lets one stable solver handle every case.
    """
    Phi = design_matrix(x, degree)  # (n, degree + 1)
    penalty = np.sqrt(lam) * np.eye(degree + 1)  # (degree + 1, degree + 1)
    penalty[0, 0] = 0.0
    A = np.vstack([Phi, penalty])  # (n + degree + 1, degree + 1)
    target = np.concatenate([y, np.zeros(degree + 1)])
    w, *_ = np.linalg.lstsq(A, target, rcond=None)
    return w  # (degree + 1,)


# endregion


# region: errors
def mse(x: np.ndarray, y: np.ndarray, w: np.ndarray) -> float:
    """Mean squared error of the polynomial w on the points (x, y)."""
    return float(np.mean((predict(x, w) - y) ** 2))


def validation_curve(split: Split, lam: float = 0.0, max_degree: int = MAX_DEGREE):
    """Train and validation error for every degree from 0 to max_degree."""
    train_errors, val_errors = [], []
    for degree in range(max_degree + 1):
        w = fit_ridge(split.x_train, split.y_train, degree, lam)
        train_errors.append(mse(split.x_train, split.y_train, w))
        val_errors.append(mse(split.x_val, split.y_val, w))
    return np.array(train_errors), np.array(val_errors)


# endregion


# region: select
def select_model(
    split: Split,
    lams: tuple[float, ...],
    max_degree: int = MAX_DEGREE,
):
    """Pick the degree and lam with the lowest validation error, then score on test once."""
    best = None
    for degree in range(max_degree + 1):
        for lam in lams:
            w = fit_ridge(split.x_train, split.y_train, degree, lam)
            val_error = mse(split.x_val, split.y_val, w)
            if best is None or val_error < best["val_error"]:
                best = {"degree": degree, "lam": lam, "w": w}
                best["val_error"] = val_error
    best["test_error"] = mse(split.x_test, split.y_test, best["w"])
    return best


# endregion


def main() -> None:
    split = make_split()
    train_errors, val_errors = validation_curve(split)
    print("degree   train MSE   validation MSE")
    for degree, (train_error, val_error) in enumerate(zip(train_errors, val_errors)):
        marker = "  <- lowest validation error" if degree == int(np.argmin(val_errors)) else ""
        print(f"{degree:6d}   {train_error:9.4f}   {val_error:14.4f}{marker}")

    print("\nDegree 14 with a penalty on large weights:")
    for lam in (0.0, 1e-6, 1e-3, 1.0, 100.0):
        w = fit_ridge(split.x_train, split.y_train, MAX_DEGREE, lam)
        print(
            f"  lam = {lam:<8g} train {mse(split.x_train, split.y_train, w):.4f}   "
            f"validation {mse(split.x_val, split.y_val, w):10.4f}   "
            f"largest |w| {np.abs(w).max():12.1f}"
        )

    best = select_model(split, lams=(0.0, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0))
    print(
        f"\nSelected on validation: degree {best['degree']}, lam {best['lam']:g} "
        f"(validation {best['val_error']:.4f}). Test error, measured once: {best['test_error']:.4f}. "
        f"The noise alone costs {NOISE**2:.4f}."
    )


if __name__ == "__main__":
    main()
