"""The same polynomial ridge regression with scikit-learn.

uv run python -m lessons.m01_learning_from_data.l03_generalization.with_sklearn
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

from lessons.m01_learning_from_data.l03_generalization.polyfit import fit_ridge, make_split


# region: sklearn
def fit_with_sklearn(
    x: np.ndarray,
    y: np.ndarray,
    degree: int,
    lam: float,
) -> np.ndarray:
    """Polynomial features, then ridge regression. Returns the weights, intercept first."""
    model = make_pipeline(
        # Columns x, x², ..., x^degree.
        PolynomialFeatures(degree, include_bias=False),
        # alpha is our lam. The intercept is fitted without a penalty.
        Ridge(alpha=lam),
    )
    model.fit(x.reshape(-1, 1), y)
    ridge = model[-1]
    return np.concatenate([[ridge.intercept_], ridge.coef_])


# endregion


def main() -> None:
    split = make_split()
    degree, lam = 9, 1e-3
    ours = fit_ridge(split.x_train, split.y_train, degree, lam)
    theirs = fit_with_sklearn(split.x_train, split.y_train, degree, lam)
    print(f"degree {degree}, lam {lam:g}")
    print("from scratch ", np.round(ours, 3))
    print("scikit-learn ", np.round(theirs, 3))


if __name__ == "__main__":
    main()
