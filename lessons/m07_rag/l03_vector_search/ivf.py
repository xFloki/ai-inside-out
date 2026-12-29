"""IVF, the inverted file index: cluster the vectors, then search only the nearest clusters.

Build: run k-means to get ``n_lists`` centroids, and keep one list of vector ids per centroid.
Search: compare the query with every centroid, pick the ``nprobe`` nearest, and scan only the
vectors in those lists. ``nprobe`` trades recall for speed: with ``nprobe = n_lists`` the search
is exact again.
"""

from __future__ import annotations

import numpy as np

from lessons.m07_rag.l03_vector_search.exact import (
    nearest,
    pairwise_squared_distances,
    squared_distances,
)


# region: kmeans
def kmeans(
    vectors: np.ndarray, k: int, rng: np.random.Generator, n_iter: int = 20
) -> tuple[np.ndarray, np.ndarray]:
    """Lloyd's algorithm. Returns ``(centroids, assignment)``: shapes (k, d) and (n,)."""
    centroids = vectors[rng.choice(len(vectors), size=k, replace=False)].copy()  # (k, d)
    assignment = np.zeros(len(vectors), dtype=np.int64)
    for _ in range(n_iter):
        assignment = pairwise_squared_distances(vectors, centroids).argmin(axis=1)  # (n,)
        for c in range(k):
            members = vectors[assignment == c]
            if len(members):  # an empty cluster keeps its old centroid
                centroids[c] = members.mean(axis=0)
    assignment = pairwise_squared_distances(vectors, centroids).argmin(axis=1)
    return centroids, assignment


# endregion


# region: ivf
class IVFIndex:
    def __init__(
        self, vectors: np.ndarray, n_lists: int, rng: np.random.Generator, n_iter: int = 20
    ) -> None:
        self.vectors = vectors  # (n, d)
        self.centroids, self.assignment = kmeans(vectors, n_lists, rng, n_iter)
        self.lists = [np.flatnonzero(self.assignment == c) for c in range(n_lists)]
        self.n_dist = 0

    def probe_order(self, query: np.ndarray) -> np.ndarray:
        """Cluster ids, nearest centroid first. Costs one distance per centroid."""
        self.n_dist += len(self.centroids)
        return nearest(squared_distances(query, self.centroids), len(self.centroids))

    def search(self, query: np.ndarray, k: int, nprobe: int = 1) -> tuple[np.ndarray, np.ndarray]:
        """Scan the ``nprobe`` nearest lists and return the best ``k`` ids and distances."""
        probed = self.probe_order(query)[:nprobe]
        ids = np.sort(np.concatenate([self.lists[c] for c in probed]))  # candidates, by id
        distances = squared_distances(query, self.vectors[ids])
        self.n_dist += len(ids)
        best = nearest(distances, k)
        return ids[best], distances[best]


# endregion
