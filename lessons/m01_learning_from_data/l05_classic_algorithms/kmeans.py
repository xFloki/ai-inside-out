"""k-means: find groups in data that has no labels.

uv run python -m lessons.m01_learning_from_data.l05_classic_algorithms.kmeans
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import make_rng
from lessons.m01_learning_from_data.l05_classic_algorithms.data import blobs


# region: kmeans
def assign(X: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """Index of the closest center for every point."""
    distance = np.linalg.norm(X[:, None, :] - centers[None, :, :], axis=2)  # (points, k)
    return distance.argmin(axis=1)


def update(X: np.ndarray, group: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """Move every center to the mean of its points. A center with no points stays put."""
    return np.array(
        [X[group == j].mean(axis=0) if np.any(group == j) else c for j, c in enumerate(centers)]
    )


def kmeans(X: np.ndarray, centers: np.ndarray, max_iter: int = 100) -> list[dict]:
    """Alternate the two steps until nothing moves. Returns every state along the way."""
    history = []
    for _ in range(max_iter):
        group = assign(X, centers)
        history.append({"centers": centers, "group": group, "inertia": inertia(X, centers, group)})
        moved = update(X, group, centers)
        if np.allclose(moved, centers):
            break
        centers = moved
    return history


# endregion


def inertia(X: np.ndarray, centers: np.ndarray, group: np.ndarray) -> float:
    """What k-means minimizes: the sum of squared distances from each point to its center."""
    return float(np.sum((X - centers[group]) ** 2))


def random_start(X: np.ndarray, k: int, seed: int) -> np.ndarray:
    """Start from ``k`` different points of the data."""
    return X[make_rng(seed).choice(len(X), size=k, replace=False)]


def main() -> None:
    X = blobs()
    print("start  steps  final inertia (k = 4)")
    for seed in range(8):
        history = kmeans(X, random_start(X, 4, seed))
        print(f"{seed:5d}  {len(history):5d}  {history[-1]['inertia']:.3f}")
    print("\n  k  best inertia of 20 starts")
    for k in range(1, 8):
        runs = [kmeans(X, random_start(X, k, seed))[-1]["inertia"] for seed in range(20)]
        print(f"{k:3d}  {min(runs):.3f}")


if __name__ == "__main__":
    main()
