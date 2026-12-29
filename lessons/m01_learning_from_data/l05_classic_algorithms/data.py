"""The two datasets of the lesson: two interleaved moons, and unlabeled blobs for k-means."""

from __future__ import annotations

import numpy as np

from lessons.common.data import toy_2d
from lessons.common.seeds import make_rng

NOISE = 0.22
N_TRAIN, N_TEST = 200, 1000
BLOB_CENTERS = np.array([[-0.62, -0.5], [-0.35, -0.72], [0.6, -0.45], [0.05, 0.6]])


def moons() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """``(X_train, y_train, X_test, y_test)``. The noise is large enough that the classes overlap."""
    X_train, y_train = toy_2d("moons", N_TRAIN, noise=NOISE, seed=0)
    X_test, y_test = toy_2d("moons", N_TEST, noise=NOISE, seed=1)
    return X_train.astype(float), y_train, X_test.astype(float), y_test


def blobs(n: int = 160, seed: int = 0) -> np.ndarray:
    """Four groups of points with the labels thrown away. Two of the groups almost touch."""
    rng = make_rng(seed)
    group = rng.integers(0, len(BLOB_CENTERS), size=n)
    return BLOB_CENTERS[group] + rng.normal(scale=0.11, size=(n, 2))
