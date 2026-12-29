"""k-nearest neighbors: no training at all, just look up the most similar examples.

uv run python -m lessons.m01_learning_from_data.l05_classic_algorithms.neighbors
"""

from __future__ import annotations

import numpy as np

from lessons.m01_learning_from_data.l05_classic_algorithms.data import moons


# region: knn
def knn_proba(X_train: np.ndarray, y_train: np.ndarray, X: np.ndarray, k: int) -> np.ndarray:
    """Share of class 1 among the ``k`` training points closest to each row of ``X``."""
    distance = np.linalg.norm(
        X[:, None, :] - X_train[None, :, :], axis=2
    )  # (rows, training points)
    nearest = np.argsort(distance, axis=1, kind="stable")[:, :k]  # (rows, k)
    return y_train[nearest].mean(axis=1)


# endregion


def main() -> None:
    X_train, y_train, X_test, y_test = moons()
    print("  k   training   test")
    for k in (1, 5, 15, 51, 151):
        scores = [
            np.mean((knn_proba(X_train, y_train, X, k) > 0.5) == y)
            for X, y in ((X_train, y_train), (X_test, y_test))
        ]
        print(f"{k:3d}      {scores[0]:.3f}  {scores[1]:.3f}")


if __name__ == "__main__":
    main()
