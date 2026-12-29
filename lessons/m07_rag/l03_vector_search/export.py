"""Export the data that the "Vector search" page shows.

    uv run python -m lessons.m07_rag.l03_vector_search.export

Writes three files to web/public/data/m07_rag/l03_vector_search/ (schemas in the README):

* ``graph.json``      300 points in the plane, the HNSW graph built on them, and recorded
                      searches for eight preset queries. The page replays them and runs its
                      own TypeScript search for queries the learner places.
* ``cells.json``      the same points cut into IVF cells, and a two-piece product quantiser.
* ``benchmark.json``  recall against cost on 10,000 real sentence embeddings.

The first two take a second. The benchmark takes minutes the first time and is read from
``.cache/`` afterwards (see benchmark.py). Running the export twice gives identical files.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l03_vector_search.benchmark import cached_benchmark, layer_sizes
from lessons.m07_rag.l03_vector_search.exact import ExactIndex, recall_at_k, squared_distances
from lessons.m07_rag.l03_vector_search.hnsw import HNSW
from lessons.m07_rag.l03_vector_search.ivf import IVFIndex
from lessons.m07_rag.l03_vector_search.pq import PQIndex

LESSON = "m07_rag/l03_vector_search"
SEED = 0
DECIMALS = 4  # every coordinate is rounded to this, so the browser sees exactly our numbers

# Queries the page offers as presets: inside clusters, between them, and out in the open.
PRESET_QUERIES = (
    (0.21, 0.24),
    (0.74, 0.79),
    (0.52, 0.47),
    (0.88, 0.16),
    (0.11, 0.86),
    (0.63, 0.22),
    (0.36, 0.67),
    (0.95, 0.52),
)


def make_points(rng: np.random.Generator, n: int = 300) -> np.ndarray:
    """Seeded 2D points in the unit square: seven clusters of different widths plus a thin haze."""
    centres = rng.uniform(0.12, 0.88, size=(7, 2))
    widths = rng.uniform(0.035, 0.08, size=7)
    n_haze = n // 6
    cluster = rng.integers(0, len(centres), size=n - n_haze)
    clustered = centres[cluster] + rng.normal(size=(n - n_haze, 2)) * widths[cluster, None]
    haze = rng.uniform(0.0, 1.0, size=(n_haze, 2))
    points = np.clip(np.concatenate([clustered, haze]), 0.02, 0.98)
    points = np.unique(np.round(points, DECIMALS), axis=0)  # distinct, so no zero-length edges
    return points[rng.permutation(len(points))]  # insertion order must not follow the clusters


# region: recording
class RecordingHNSW(HNSW):
    """The lesson's HNSW, writing down every step of a search so the page can replay it."""

    trace: list[dict] | None = None

    def on_step(self, layer: int, node: int, fresh: list[int] | None, results: list) -> None:
        if self.trace is None:
            return
        step: dict = {"layer": layer, "node": node}
        if fresh is None:
            step["stop"] = True  # this candidate is farther than every kept result: layer done
        else:
            step["evaluated"] = list(fresh)  # neighbours whose distance was computed, in link order
        step["results"] = [n for _, n in sorted((-d, -n) for d, n in results)]  # nearest first
        step["n_dist"] = self.n_dist  # distance computations so far, entry point included
        self.trace.append(step)

    def traced_search(self, query: np.ndarray, k: int, ef: int) -> tuple[list[int], list[dict]]:
        self.trace, self.n_dist = [], 0
        ids, _ = self.search(query, k, ef=ef)
        trace, self.trace = self.trace, None
        return ids.tolist(), trace


# endregion


def build_graph(
    points: np.ndarray,
    queries: np.ndarray,
    rng: np.random.Generator,
    *,
    M: int = 5,
    ef_construction: int = 40,
    ef: int = 6,
    k: int = 3,
    check_efs: Sequence[int] = (1, 3, 12, 30),
) -> dict:
    """The HNSW graph on ``points`` and a recorded search for every query."""
    index = RecordingHNSW.build(points, rng, M=M, ef_construction=ef_construction)
    exact = ExactIndex(points)
    recorded = []
    for query in queries:
        truth = exact.search(query, k)[0]
        result, trace = index.traced_search(query, k, ef)
        checks = []
        for other_ef in check_efs:  # the same search at other beam widths, for testing the port
            ids, other = index.traced_search(query, k, other_ef)
            checks.append(
                {"ef": other_ef, "result": ids, "n_dist": index.n_dist, "n_steps": len(other)}
            )
        recorded.append(
            {
                "point": query.tolist(),
                "exact": truth.tolist(),
                "result": result,
                "recall": round(recall_at_k(np.array(result), truth), DECIMALS),
                "n_dist": trace[-1]["n_dist"],
                "trace": trace,
                "checks": checks,
            }
        )
    return {
        "params": {"M": M, "M0": index.M0, "ef_construction": ef_construction, "ef": ef, "k": k},
        "points": points.tolist(),
        "levels": index.levels,
        "links": index.links,
        "entry": index.entry,
        "nodes_per_layer": layer_sizes(index),
        "queries": recorded,
    }


def voronoi_cell(centroids: np.ndarray, c: int) -> list[list[float]]:
    """The region of the unit square that is nearer to centroid ``c`` than to any other.

    Start from the whole square and cut it with one straight line per other centroid
    (the perpendicular bisector), keeping the side that contains ``c``.
    """
    polygon = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    a = centroids[c]
    for b in np.delete(centroids, c, axis=0):
        normal, limit = 2.0 * (b - a), b @ b - a @ a  # inside when normal · p <= limit
        cut = []
        for p, q in zip(polygon, polygon[1:] + polygon[:1]):
            side_p, side_q = normal @ p - limit, normal @ q - limit
            if side_p <= 0:
                cut.append(p)
            if (side_p < 0 < side_q) or (side_q < 0 < side_p):  # the edge crosses the line
                t = side_p / (side_p - side_q)
                cut.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        polygon = cut
    return np.round(np.array(polygon), DECIMALS).tolist()


def build_cells(
    points: np.ndarray,
    queries: np.ndarray,
    rng: np.random.Generator,
    *,
    n_lists: int = 12,
    k: int = 3,
    nprobes: Sequence[int] = (1, 2, 3),
    pq_centroids: int = 8,
) -> dict:
    """IVF cells on ``points`` and what each query finds for a few values of nprobe."""
    ivf = IVFIndex(points, n_lists, rng)
    # Round the centroids, then re-assign, so the exported cells are exactly the index we query.
    ivf.centroids = np.round(ivf.centroids, DECIMALS)
    ivf.assignment = np.array([squared_distances(p, ivf.centroids).argmin() for p in points])
    ivf.lists = [np.flatnonzero(ivf.assignment == c) for c in range(n_lists)]

    exact = ExactIndex(points)
    recorded = []
    for query in queries:
        ivf.n_dist = 0
        order = ivf.probe_order(query).tolist()
        results = []
        for nprobe in nprobes:
            ivf.n_dist = 0
            ids, _ = ivf.search(query, k, nprobe=nprobe)
            results.append({"nprobe": nprobe, "result": ids.tolist(), "n_dist": ivf.n_dist})
        recorded.append(
            {
                "point": query.tolist(),
                "exact": exact.search(query, k)[0].tolist(),
                "probe_order": order,
                "results": results,
            }
        )

    # Product quantisation in two dimensions: one piece is x, the other is y.
    pq = PQIndex(points, 2, rng, n_centroids=pq_centroids, n_iter=20)
    codebooks = np.round(pq.codebooks[:, :, 0].astype(np.float64), DECIMALS)  # (2, n_centroids)
    codes = np.abs(points[:, :, None] - codebooks[None]).argmin(axis=2)  # (n, 2), from rounded
    decoded = codebooks[np.arange(2), codes]  # (n, 2): where each point lands after decoding
    error = float(np.sqrt(((points - decoded) ** 2).sum(axis=1)).mean())
    return {
        "n_lists": n_lists,
        "k": k,
        "centroids": ivf.centroids.tolist(),
        "assignment": ivf.assignment.tolist(),
        "polygons": [voronoi_cell(ivf.centroids, c) for c in range(n_lists)],
        "queries": recorded,
        "pq": {
            "pieces": 2,
            "n_centroids": pq_centroids,
            "bits_per_point": int(2 * np.log2(pq_centroids)),
            "codebooks": codebooks.tolist(),
            "codes": codes.tolist(),
            "mean_error": round(error, DECIMALS),
        },
    }


def main(benchmark: dict | None = None) -> None:
    """Write all three files. Tests pass a small ``benchmark`` so they never load the model."""
    rng = seed_everything(SEED)
    points = make_points(rng)
    queries = np.array(PRESET_QUERIES)
    graph = build_graph(points, queries, rng)
    cells = build_cells(points, queries, rng)
    if benchmark is None:
        benchmark = cached_benchmark()
    # digits=None: these files hold coordinates already rounded to four decimals, kept exact.
    print(f"wrote {write_json(LESSON, 'graph', graph, seed=SEED, digits=None)}")
    print(f"wrote {write_json(LESSON, 'cells', cells, seed=SEED, digits=None)}")
    print(f"wrote {write_json(LESSON, 'benchmark', benchmark, seed=SEED)}")


if __name__ == "__main__":
    main()
