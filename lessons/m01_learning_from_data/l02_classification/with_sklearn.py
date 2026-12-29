"""The same model with scikit-learn, to check the from-scratch version against a library.

uv run python -m lessons.m01_learning_from_data.l02_classification.with_sklearn
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression

from lessons.common.data import toy_2d
from lessons.m01_learning_from_data.l02_classification.logistic import train


# region: sklearn
def fit_with_sklearn(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float]:
    """Fit the same model with scikit-learn and return (w, b).

    scikit-learn regularizes by default: it adds a penalty on large weights, the
    subject of the next lesson. A penalty of 0 makes it solve exactly our problem.
    The tight tolerance makes it run until the weights stop changing.
    """
    try:
        model = LogisticRegression(alpha=0.0, tol=1e-10)  # scikit-learn 1.10 and later
    except TypeError:
        model = LogisticRegression(C=np.inf, tol=1e-10)  # older: C is 1 / alpha
    model.fit(X, y)
    return model.coef_[0], float(model.intercept_[0])


# endregion


def main() -> None:
    X, y = toy_2d("moons", n=120, seed=0)
    w, b, _ = train(X, y, lr=2.0, steps=3000)
    w_lib, b_lib = fit_with_sklearn(X, y)
    print(f"from scratch  w = [{w[0]:+.3f}, {w[1]:+.3f}]  b = {b:+.3f}")
    print(f"scikit-learn  w = [{w_lib[0]:+.3f}, {w_lib[1]:+.3f}]  b = {b_lib:+.3f}")


if __name__ == "__main__":
    main()
