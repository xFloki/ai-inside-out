"""HNSW, hierarchical navigable small world graphs, from scratch.

Every vector is a node in a graph whose edges join it to a few near neighbours. A search
walks the graph: it starts somewhere and keeps moving to whichever neighbour is closer to
the query. To make the walk short, the graph has layers. Layer 0 holds every node. Each
higher layer holds a random subset of the layer below (about one node in ``M``), so the top
layers are sparse and their edges are long. A search starts at the top, takes a few long hops,
and drops down a layer each time it cannot get closer, until it reaches layer 0, where a wider
search (``ef`` candidates kept at once) collects the answer.

This follows Malkov and Yashunin (2018): Algorithm 1 (insert), 2 (search one layer),
4 (select neighbours with the heuristic) and 5 (search). Simplifications: no deletions, the
heuristic does not extend its candidates or keep pruned ones, and everything is plain Python
with one NumPy call per expanded node.

Ties are broken the same way everywhere: pairs ``(distance, node id)`` are compared as
tuples, so of two nodes at the same distance the one with the lower id counts as nearer.

Run the demo from the repository root (random clustered vectors, no model needed):

    uv run python -m lessons.m07_rag.l03_vector_search.hnsw
"""

from __future__ import annotations

import heapq
import math

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m07_rag.l03_vector_search.exact import ExactIndex, recall_at_k, squared_distances

Scored = tuple[float, int]  # (squared distance to the query, node id)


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

    def on_step(self, layer: int, node: int, fresh: list[int] | None, results: list) -> None:
        """Called once per expanded node. Does nothing here; the exporter records it."""

    # region: search_layer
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
            if (d, node) > worst:  # nothing left that could improve the results
                self.on_step(layer, node, None, results)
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
            self.on_step(layer, node, fresh, results)
        return sorted((-d, -node) for d, node in results)

    # endregion

    # region: search
    def search(self, query: np.ndarray, k: int, ef: int = 50) -> tuple[np.ndarray, np.ndarray]:
        """Return the ids and squared distances of (approximately) the ``k`` nearest vectors."""
        best = [(self.distances(query, [self.entry])[0], self.entry)]
        for layer in range(self.levels[self.entry], 0, -1):
            best = self.search_layer(query, best, 1, layer)  # greedy: keep one node
        best = self.search_layer(query, best, max(ef, k), 0)[:k]  # wide search on layer 0
        return np.array([node for _, node in best]), np.array([d for d, _ in best])

    # endregion

    # region: insert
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
            for _, other in self.select_neighbours(best, self.M):
                self.links[node][layer].append(other)
                self.links[other][layer].append(node)
                self.shrink(other, layer)
        if level > top:
            self.entry = node  # a new tallest node becomes the entry point

    # endregion

    # region: select_neighbours
    def select_neighbours(self, candidates: list[Scored], M: int) -> list[Scored]:
        """Keep a candidate only if it is closer to the new point than to every neighbour kept so far.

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
            self.links[node][layer] = [n for _, n in self.select_neighbours(scored, limit)]

    # endregion


def main() -> None:
    rng = seed_everything(0)
    centres = rng.normal(size=(20, 32))  # 20 clusters in 32 dimensions

    def sample(n: int) -> np.ndarray:
        return centres[rng.integers(0, 20, size=n)] + 0.6 * rng.normal(size=(n, 32))

    vectors, queries = sample(3000), sample(100)
    index = HNSW.build(vectors, rng, M=12, ef_construction=80)
    levels = np.array(index.levels)
    sizes = [int((levels >= layer).sum()) for layer in range(levels.max() + 1)]
    print(f"{len(vectors):,} vectors, M = {index.M}, nodes per layer: {sizes}")

    exact = ExactIndex(vectors)
    truth = [exact.search(q, 10)[0] for q in queries]
    print(f"exact search    recall@10 1.000   {len(vectors):>5,} distance computations per query")
    for ef in (10, 30, 100):
        index.n_dist = 0
        found = [index.search(q, 10, ef=ef)[0] for q in queries]
        recall = np.mean([recall_at_k(f, t) for f, t in zip(found, truth)])
        cost = index.n_dist / len(queries)
        print(
            f"HNSW ef = {ef:>3}   recall@10 {recall:.3f}   {cost:>5,.0f} distance computations per query"
        )


if __name__ == "__main__":
    main()
