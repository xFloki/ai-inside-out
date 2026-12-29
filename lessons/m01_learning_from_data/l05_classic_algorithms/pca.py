"""Principal component analysis: the directions in which the data varies most.

uv run python -m lessons.m01_learning_from_data.l05_classic_algorithms.pca
"""

from __future__ import annotations

import numpy as np
from sklearn.datasets import load_digits


# region: pca
def pca(X: np.ndarray, n_components: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return the mean, the directions ``(n_components, features)`` and the variance of each."""
    mean = X.mean(axis=0)
    # The right singular vectors of the centered data are the directions, best first.
    _, singular, directions = np.linalg.svd(X - mean, full_matrices=False)
    variance = singular**2 / len(X)
    return mean, directions[:n_components], variance


# endregion


def main() -> None:
    X = load_digits().data  # 1,797 images of digits, 8 x 8 = 64 numbers each
    mean, directions, variance = pca(X, 64)
    share = np.cumsum(variance) / variance.sum()
    print("numbers kept  variance kept  mean squared error per pixel (pixels run from 0 to 16)")
    for k in (1, 2, 5, 10, 21, 64):
        codes = (X - mean) @ directions[:k].T  # (images, k)
        rebuilt = mean + codes @ directions[:k]
        print(f"{k:12d}  {share[k - 1]:13.3f}  {np.mean((X - rebuilt) ** 2):.2f}")


if __name__ == "__main__":
    main()
