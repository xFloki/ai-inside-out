"""Search with a condition: "the lines nearest to this one, but only Juliet's".

A graph index answers "which vectors are nearest". Add a condition and there are three ways to go:

    after    search as usual, then drop what does not match
    inside   walk the graph over every node, but keep only matching ones
    scan     find the matching rows first and measure all of them, with no graph

Deleted rows are the same problem: "nearest, but only what still exists".
"""

from __future__ import annotations

import heapq

import numpy as np

from lessons.m07_rag.l08_vector_database_in_use.hnsw import HNSW, squared_distances


# region: after
def search_after(index: HNSW, query: np.ndarray, matches: np.ndarray, k: int, ef: int) -> list[int]:
    """Take the ``ef`` nearest rows of any kind, then keep the ones that match."""
    found, _ = index.search(query, k=ef, ef=ef)
    return [int(row) for row in found if matches[row]][:k]


# endregion


# region: inside
def search_inside(
    index: HNSW, query: np.ndarray, matches: np.ndarray, k: int, ef: int
) -> list[int]:
    """Walk through every node, but keep only the ones that match."""
    start = (index.distances(query, [index.entry])[0], index.entry)
    for layer in range(index.levels[index.entry], 0, -1):
        start = index.search_layer(query, [start], 1, layer)[0]
    visited, to_visit = {start[1]}, [start]
    # kept is a heap with its farthest node on top
    kept = [(-start[0], -start[1])] if matches[start[1]] else []
    while to_visit:
        distance, node = heapq.heappop(to_visit)
        if len(kept) == ef and distance > -kept[0][0]:
            break
        fresh = [n for n in index.links[node][0] if n not in visited]
        visited.update(fresh)
        for d, n in zip(index.distances(query, fresh), fresh):
            if len(kept) < ef or d < -kept[0][0]:
                heapq.heappush(to_visit, (d, n))  # matching or not
                if matches[n]:
                    heapq.heappush(kept, (-d, -n))
                    if len(kept) > ef:
                        heapq.heappop(kept)
    return [-n for d, n in sorted(kept, reverse=True)][:k]


# endregion


# region: scan
def search_scan(index: HNSW, query: np.ndarray, matches: np.ndarray, k: int) -> list[int]:
    """Measure every matching row. Always right, and it costs one distance per match."""
    rows = np.flatnonzero(matches)
    distances = squared_distances(query, index.vectors[rows])
    index.n_dist += len(rows)
    return rows[np.argsort(distances, kind="stable")[:k]].tolist()


# endregion
