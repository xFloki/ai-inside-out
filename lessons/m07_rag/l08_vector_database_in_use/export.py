"""Export the data that the "A vector database in use" page shows.

    uv run python -m lessons.m07_rag.l08_vector_database_in_use.export

Writes three files to web/public/data/m07_rag/l08_vector_database_in_use/:

* ``map.json``     300 points in the plane, an HNSW graph on them, and the results of the three
                   filtered searches for a few queries. The page runs its own port of the searches.
* ``costs.json``   what a condition and deleted rows cost on 10,000 real vectors, and PostgreSQL.
* ``sync.json``    the rows of one handbook page after an edit, for three ways to sync.

The benchmark takes about four minutes. Running the export twice gives identical files.
"""

from __future__ import annotations

import json

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l08_vector_database_in_use.benchmark import run_benchmark
from lessons.m07_rag.l08_vector_database_in_use.filtered import (
    search_after,
    search_inside,
    search_scan,
)
from lessons.m07_rag.l08_vector_database_in_use.hnsw import HNSW
from lessons.m07_rag.l08_vector_database_in_use.store import QUESTION, run_all
from lessons.m07_rag.l08_vector_database_in_use.with_postgres import RESULTS

LESSON = "m07_rag/l08_vector_database_in_use"
SEED = 0
K, EF = 3, 12
SIZES = (300, 150, 60, 30, 15, 6)  # how many of the 300 points match
QUERIES = ((0.45, 0.42), (0.21, 0.24), (0.74, 0.79), (0.88, 0.16), (0.36, 0.67))


def make_points(rng: np.random.Generator, n: int = 300) -> np.ndarray:
    """Seven clusters and a thin haze in the unit square, rounded so the browser sees the same."""
    centers = rng.uniform(0.12, 0.88, size=(7, 2))
    n_haze = n // 6
    near = centers[rng.integers(0, 7, size=n - n_haze)]
    points = np.concatenate(
        [near + 0.07 * rng.normal(size=near.shape), rng.uniform(0.03, 0.97, size=(n_haze, 2))]
    )
    return np.round(np.clip(points, 0.03, 0.97), 4)[rng.permutation(n)]


def build_map() -> dict:
    rng = seed_everything(SEED)
    index = HNSW.build(make_points(rng), rng, M=5, ef_construction=40)
    rank = rng.permutation(len(index.vectors))  # a row matches when its rank is below the size
    checks = []
    for size in SIZES:
        matches = rank < size
        for query in np.array(QUERIES):
            for way, search in {
                "after": lambda q, m=matches: search_after(index, q, m, K, EF),
                "inside": lambda q, m=matches: search_inside(index, q, m, K, EF),
                "scan": lambda q, m=matches: search_scan(index, q, m, K),
            }.items():
                index.n_dist = 0
                found = search(query)
                checks.append(
                    {
                        "size": size,
                        "query": query,
                        "way": way,
                        "found": found,
                        "distances": index.n_dist,
                    }
                )
    return {
        "k": K,
        "ef": EF,
        "sizes": SIZES,
        "queries": QUERIES,
        "points": index.vectors,
        "rank": rank,
        "levels": index.levels,
        "links": index.links,
        "entry": index.entry,
        "checks": checks,
    }


def build_costs() -> dict:
    return {**run_benchmark(), "postgres": json.loads(RESULTS.read_text(encoding="utf-8"))}


def main() -> None:
    sync = {"question": QUESTION, "runs": run_all()}
    for name, data in (("map", build_map()), ("sync", sync), ("costs", build_costs())):
        print(f"wrote {write_json(LESSON, name, data, seed=SEED)}")


if __name__ == "__main__":
    main()
