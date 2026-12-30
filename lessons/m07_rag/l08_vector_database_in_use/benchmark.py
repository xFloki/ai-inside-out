"""What a condition and what deleted rows cost, on 10,000 real vectors.

    uv run python -m lessons.m07_rag.l08_vector_database_in_use.benchmark     # about 4 minutes

The rows are lines of Shakespeare and the condition is who says them: a group of characters that
together have about half of the lines, a quarter, and so on. The truth is always the exact answer among the
rows that match, so recall@10 counts how much of it comes back. Cost is counted in distances.
"""

from __future__ import annotations

import copy
from collections import Counter
from collections.abc import Callable, Sequence

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m07_rag.l08_vector_database_in_use.embedder import Line, load_vectors
from lessons.m07_rag.l08_vector_database_in_use.filtered import (
    search_after,
    search_inside,
    search_scan,
)
from lessons.m07_rag.l08_vector_database_in_use.hnsw import HNSW

K, EF = 10, 50
SHARES = (0.5, 0.25, 0.1, 0.05, 0.025, 0.01, 0.005)
DELETED = (0.25, 0.5, 0.75, 0.9)


def speakers_with(lines: Sequence[Line], share: float, rng: np.random.Generator) -> np.ndarray:
    """True for the lines of a random group of speakers with about ``share`` of all lines."""
    count = Counter(line.speaker for line in lines)
    names = sorted(count)
    rng.shuffle(names)
    group, size = set(), 0
    for name in names:
        if size + count[name] <= share * len(lines) * 1.05:
            group.add(name)
            size += count[name]
    return np.array([line.speaker in group for line in lines])


def measure(search: Callable, index: HNSW, queries: np.ndarray, matches: np.ndarray) -> dict:
    """Mean recall@K, rows returned and distances of ``search(query)`` over the queries."""
    index.n_dist = 0
    found = [search(query) for query in queries]
    cost = index.n_dist / len(queries)
    truth = [search_scan(index, query, matches, K) for query in queries]
    return {
        "recall": float(np.mean([len(set(f) & set(t)) / len(t) for f, t in zip(found, truth)])),
        "returned": float(np.mean([len(f) for f in found])),
        "distances": float(cost),
    }


def filters(index: HNSW, queries: np.ndarray, lines: Sequence[Line]) -> list[dict]:
    """The three searches, as the condition gets rarer."""
    rows = []
    masks = [np.ones(len(lines), dtype=bool)]
    masks += [speakers_with(lines, share, seed_everything(0)) for share in SHARES]
    for matches in masks:
        ways = {
            "after": lambda q, m=matches: search_after(index, q, m, K, EF),
            "inside": lambda q, m=matches: search_inside(index, q, m, K, EF),
            "scan": lambda q, m=matches: search_scan(index, q, m, K),
        }
        result = {name: measure(way, index, queries, matches) for name, way in ways.items()}
        rows.append({"matching": int(matches.sum()), **result})
    return rows


# region: cut_out
def cut_out(index: HNSW, alive: np.ndarray) -> HNSW:
    """Take the deleted nodes and their links away, and repair nothing."""
    cut = copy.copy(index)
    cut.links = [
        [[n for n in layer if alive[n]] for layer in layers] if alive[node] else []
        for node, layers in enumerate(index.links)
    ]
    cut.entry = max(np.flatnonzero(alive), key=lambda node: index.levels[node])
    return cut


# endregion


def deletions(index: HNSW, queries: np.ndarray) -> list[dict]:
    """Three ways to delete a random part of the rows, and what a search costs afterwards."""
    n = len(index.vectors)
    order = seed_everything(1).permutation(n)
    everything = np.ones(n, dtype=bool)
    plain = measure(lambda q: search_after(index, q, everything, K, EF), index, queries, everything)
    rows = [{"deleted": 0.0, "marked": plain, "cut": plain, "rebuilt": plain}]
    for share in DELETED:
        alive = everything.copy()
        alive[order[: round(share * n)]] = False
        cut = cut_out(index, alive)
        left = np.flatnonzero(alive)
        fresh = HNSW.build(index.vectors[left], seed_everything(0), M=index.M)
        build = fresh.n_dist
        rows.append(
            {
                "deleted": share,
                "build": build,  # distances to rebuild the graph once
                "marked": measure(
                    lambda q, a=alive: search_inside(index, q, a, K, EF), index, queries, alive
                ),
                "cut": measure(
                    lambda q, c=cut: c.search(q, K, EF)[0].tolist(), cut, queries, alive
                ),
                "rebuilt": measure(
                    lambda q, f=fresh: f.search(q, K, EF)[0].tolist(),
                    fresh,
                    queries,
                    np.ones(len(left), dtype=bool),
                ),
            }
        )
    return rows


def crossing(index: HNSW, queries: np.ndarray, lines: Sequence[Line]) -> float:
    """The largest share tried at which measuring every match is cheaper than the graph."""
    for share in (0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1):
        matches = speakers_with(lines, share, seed_everything(0))
        walk = measure(
            lambda q, m=matches: search_inside(index, q, m, K, EF), index, queries, matches
        )
        if matches.sum() < walk["distances"]:
            return share
    return 0.0


def run_benchmark(n: int = 10_000, n_queries: int = 200) -> dict:
    vectors, queries, lines = load_vectors(n, n_queries)
    index = HNSW.build(vectors, seed_everything(0), M=16)
    return {
        "n": n,
        "n_queries": n_queries,
        "k": K,
        "ef": EF,
        "filters": filters(index, queries, lines),
        "deletions": deletions(index, queries),
        "crossings": [
            {"n": size, "share": crossing(part, queries, lines[:size])}
            for size, part in (
                (n // 4, HNSW.build(vectors[: n // 4], seed_everything(0), M=16)),
                (n // 2, HNSW.build(vectors[: n // 2], seed_everything(0), M=16)),
                (n, index),
            )
        ],
    }


def table(rows: list[dict], first: str, names: Sequence[str]) -> str:
    out = [f"{first:>9}" + "".join(f"  {name:>8}  rows  distances" for name in names)]
    for row in rows:
        cells = "".join(
            f"  {row[name]['recall']:>8.3f}  {row[name]['returned']:>4.1f}  {row[name]['distances']:>9,.0f}"
            for name in names
        )
        out.append(f"{row[first]:>9,}" + cells)
    return "\n".join(out)


def main() -> None:
    result = run_benchmark()
    print(f"{result['n']:,} rows, {result['n_queries']} queries, recall@{K}, ef = {EF}\n")
    print("A condition that fewer and fewer rows match:")
    print(table(result["filters"], "matching", ("after", "inside", "scan")))
    print(
        "\nMeasuring every match is cheaper than walking the graph when the share of matches is at most:"
    )
    for row in result["crossings"]:
        print(f"{row['n']:>9,} rows: {row['share']:.0%}")
    print("\nA growing part of the rows deleted:")
    print(table(result["deletions"], "deleted", ("marked", "cut", "rebuilt")))
    half = result["deletions"][2]
    print(f"\nRebuilding without the deleted half took {half['build']:,} distances.")


if __name__ == "__main__":
    main()
