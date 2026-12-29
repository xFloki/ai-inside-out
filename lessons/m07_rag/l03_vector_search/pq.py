"""Product quantisation: store each vector in a handful of bytes.

Cut every vector into ``m`` pieces. For each piece position, learn 256 typical pieces with
k-means (a codebook). A vector is then stored as ``m`` bytes: for each piece, the number of
the nearest codebook entry. A 384-dimensional float32 vector takes 1,536 bytes; with
``m = 32`` it takes 32.

Search never decompresses anything. For a query it first builds a table with the distance
from each query piece to each of the 256 codebook entries; the distance to a stored vector is
then ``m`` table look-ups added together. This is the asymmetric distance: the query stays
exact, only the stored vectors are approximated.
"""

from __future__ import annotations

import numpy as np

from lessons.m07_rag.l03_vector_search.exact import nearest, squared_distances
from lessons.m07_rag.l03_vector_search.ivf import kmeans


# region: pq_train
class PQIndex:
    def __init__(
        self,
        vectors: np.ndarray,
        m: int,
        rng: np.random.Generator,
        n_centroids: int = 256,
        n_iter: int = 10,
    ) -> None:
        n, d = vectors.shape
        assert d % m == 0, "the dimension must be divisible by the number of pieces"
        self.m, self.piece = m, d // m
        self.codebooks = np.zeros((m, n_centroids, self.piece), dtype=np.float32)
        self.codes = np.zeros((n, m), dtype=np.uint8)  # the whole index: m bytes per vector
        for j in range(m):
            part = vectors[:, j * self.piece : (j + 1) * self.piece]  # (n, piece)
            self.codebooks[j], self.codes[:, j] = kmeans(part, n_centroids, rng, n_iter)
        self.n_lookups = 0

    # endregion

    # region: pq_search
    def distance_table(self, query: np.ndarray) -> np.ndarray:
        """Distance from each query piece to each codebook entry: shape (m, n_centroids)."""
        pieces = query.reshape(self.m, 1, self.piece)  # (m, 1, piece)
        diff = self.codebooks - pieces  # (m, n_centroids, piece)
        return (diff * diff).sum(axis=2)

    def search(self, query: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
        """Approximate distances to every stored vector, from table look-ups only."""
        table = self.distance_table(query)  # (m, n_centroids)
        distances = table[np.arange(self.m), self.codes].sum(axis=1)  # (n,)
        self.n_lookups += self.codes.size
        ids = nearest(distances, k)
        return ids, distances[ids]

    def reconstruct(self, ids: np.ndarray) -> np.ndarray:
        """Decode stored vectors: glue the codebook entries back together. Shape (len(ids), d)."""
        pieces = self.codebooks[np.arange(self.m), self.codes[ids]]  # (len(ids), m, piece)
        return pieces.reshape(len(ids), -1)

    # endregion


# region: rerank
def rerank(
    query: np.ndarray, ids: np.ndarray, vectors: np.ndarray, k: int
) -> tuple[np.ndarray, np.ndarray]:
    """Re-score a short list with exact distances. Needs the original vectors (on disk, say)."""
    ids = np.sort(ids)
    distances = squared_distances(query, vectors[ids])
    best = nearest(distances, k)
    return ids[best], distances[best]


# endregion
