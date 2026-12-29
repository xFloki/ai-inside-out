"""Exact nearest-neighbour search: compare the query with every vector.

This is the baseline every other index in this lesson is measured against. It is always
right, and its cost is exactly ``n`` distance computations per query.

Distances are squared Euclidean distances throughout the lesson. For unit-length vectors
(which sentence embeddings usually are) ranking by squared Euclidean distance is the same
as ranking by cosine similarity, because ``|a - b|² = 2 - 2 a·b``.
"""

from __future__ import annotations

import numpy as np


# region: distances
def squared_distances(query: np.ndarray, vectors: np.ndarray) -> np.ndarray:
    """Squared Euclidean distance from one query to each row of ``vectors``."""
    diff = vectors - query  # (n, d)
    return (diff * diff).sum(axis=1)  # (n,)


def pairwise_squared_distances(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """All distances between rows of ``a`` and rows of ``b``, using |a|² + |b|² - 2 a·b."""
    a2 = (a * a).sum(axis=1)[:, None]  # (n, 1)
    b2 = (b * b).sum(axis=1)[None, :]  # (1, m)
    return np.maximum(a2 + b2 - 2.0 * (a @ b.T), 0.0)  # (n, m)


def nearest(distances: np.ndarray, k: int) -> np.ndarray:
    """Positions of the ``k`` smallest distances, nearest first. Ties go to the lower position."""
    return np.argsort(distances, kind="stable")[:k]


# endregion


# region: exact
class ExactIndex:
    """Brute force. ``n_dist`` counts distance computations, the cost measure of this lesson."""

    def __init__(self, vectors: np.ndarray) -> None:
        self.vectors = vectors  # (n, d)
        self.n_dist = 0

    def search(self, query: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
        """Return the ids and squared distances of the ``k`` nearest vectors."""
        distances = squared_distances(query, self.vectors)  # (n,)
        self.n_dist += len(distances)
        ids = nearest(distances, k)
        return ids, distances[ids]


# endregion


def recall_at_k(found: np.ndarray, truth: np.ndarray) -> float:
    """Fraction of the true nearest neighbours that an approximate search returned."""
    return len(set(found.tolist()) & set(truth.tolist())) / len(truth)
