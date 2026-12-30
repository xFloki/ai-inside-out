"""The HNSW index of lesson 4, copied so that this lesson can change what a search keeps.

Every vector is a node in a layered graph. A search enters at the top, hops greedily towards the
query, and on layer 0 keeps the ``ef`` best nodes it has seen. ``n_dist`` counts the distances it
computed. `m07_rag/l04_vector_search` explains how the graph is built, step by step.
"""

from __future__ import annotations

import heapq
import math

import numpy as np

Scored = tuple[float, int]  # (squared distance to the query, node id)


def squared_distances(query: np.ndarray, vectors: np.ndarray) -> np.ndarray:
    """Squared Euclidean distance from one query to each row of ``vectors``."""
    diff = vectors - query  # (n, d)
    return (diff * diff).sum(axis=1)  # (n,)


class HNSW:
    def __init__(
        self,
        vectors: np.ndarray,
        rng: np.random.Generator,
        M: int = 16,
        ef_construction: int = 100,
    ) -> None:
        self.vectors = vectors  # (n, d); node i is row i
        self.rng = rng
        self.M = M  # links per node on the upper layers
        self.M0 = 2 * M  # layer 0 is denser: up to 2M links
        self.ef_construction = ef_construction
        self.mL = 1.0 / math.log(M)  # level multiplier: P(level >= l) = M ** -l
        self.levels: list[int] = [-1] * len(vectors)  # top layer of each node, -1 = not inserted
        self.links: list[list[list[int]]] = [[] for _ in vectors]  # links[node][layer] -> ids
        self.entry = -1  # the node where every search starts (it lives on the top layer)
        self.n_dist = 0

    @classmethod
    def build(cls, vectors: np.ndarray, rng: np.random.Generator, **params: int) -> HNSW:
        index = cls(vectors, rng, **params)
        for node in range(len(vectors)):
            index.insert(node)
        return index

    def distances(self, query: np.ndarray, nodes: list[int]) -> list[float]:
        self.n_dist += len(nodes)
        return squared_distances(query, self.vectors[nodes]).tolist()

    def search_layer(self, query: np.ndarray, entry: list[Scored], ef: int, layer: int):
        """Best-first search on one layer. Returns up to ``ef`` (distance, node), nearest first."""
        visited = {node for _, node in entry}
        candidates = list(entry)  # min-heap: the nearest unexpanded node is on top
        results = [(-d, -node) for d, node in entry]  # max-heap: the worst kept node is on top
        heapq.heapify(candidates)
        heapq.heapify(results)
        while candidates:
            d, node = heapq.heappop(candidates)
            worst = (-results[0][0], -results[0][1])
            if (d, node) > worst:  # bet: nothing beyond this one is closer
                break
            fresh = [e for e in self.links[node][layer] if e not in visited]
            visited.update(fresh)
            for d_e, e in zip(self.distances(query, fresh), fresh):
                if len(results) < ef or (d_e, e) < worst:
                    heapq.heappush(candidates, (d_e, e))
                    heapq.heappush(results, (-d_e, -e))
                    if len(results) > ef:
                        heapq.heappop(results)  # drop the worst, keep ef
                    worst = (-results[0][0], -results[0][1])
        return sorted((-d, -node) for d, node in results)

    def search(self, query: np.ndarray, k: int, ef: int = 50) -> tuple[np.ndarray, np.ndarray]:
        """Return the ids and squared distances of (approximately) the ``k`` nearest vectors."""
        best = [(self.distances(query, [self.entry])[0], self.entry)]
        for layer in range(self.levels[self.entry], 0, -1):
            best = self.search_layer(query, best, 1, layer)  # greedy: keep one node
        best = self.search_layer(query, best, max(ef, k), 0)[:k]  # wide search on layer 0
        return np.array([node for _, node in best]), np.array([d for d, _ in best])

    def insert(self, node: int) -> None:
        """Add ``vectors[node]`` to the graph."""
        query = self.vectors[node]
        level = int(-math.log(1.0 - self.rng.random()) * self.mL)  # mostly 0, rarely high
        self.levels[node] = level
        self.links[node] = [[] for _ in range(level + 1)]
        if self.entry < 0:  # the first node is the whole graph
            self.entry = node
            return
        top = self.levels[self.entry]
        best = [(self.distances(query, [self.entry])[0], self.entry)]
        for layer in range(top, level, -1):  # above the node's own level: just descend
            best = self.search_layer(query, best, 1, layer)
        for layer in range(min(level, top), -1, -1):  # from its level down: connect
            best = self.search_layer(query, best, self.ef_construction, layer)
            for _, other in self.select_neighbors(best, self.M):
                self.links[node][layer].append(other)
                self.links[other][layer].append(node)
                self.shrink(other, layer)
        if level > top:
            self.entry = node  # a new tallest node becomes the entry point

    def select_neighbors(self, candidates: list[Scored], M: int) -> list[Scored]:
        """Keep a candidate only if it is closer to the new point than to every neighbor kept so far.

        ``candidates`` are sorted nearest first. Taking simply the M nearest would link a point
        only inside its own cluster; this rule keeps links that point in different directions,
        which is what lets a search cross from one cluster to another.
        """
        kept: list[Scored] = []
        for d, node in candidates:
            to_kept = self.distances(self.vectors[node], [other for _, other in kept])
            if all(d < d_other for d_other in to_kept):
                kept.append((d, node))
                if len(kept) == M:
                    break
        return kept

    def shrink(self, node: int, layer: int) -> None:
        """If ``node`` has too many links on ``layer``, re-select them with the same rule."""
        limit = self.M0 if layer == 0 else self.M
        linked = self.links[node][layer]
        if len(linked) > limit:
            scored = sorted(zip(self.distances(self.vectors[node], linked), linked))
            self.links[node][layer] = [n for _, n in self.select_neighbors(scored, limit)]
