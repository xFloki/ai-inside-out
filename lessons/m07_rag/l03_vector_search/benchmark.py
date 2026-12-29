"""Measure every index on real vectors: how much recall does each one buy, and at what cost?

    uv run python -m lessons.m07_rag.l03_vector_search.benchmark            # cached after the first run
    uv run python -m lessons.m07_rag.l03_vector_search.benchmark --force    # measure again

The data are 10,000 lines of Shakespeare embedded with all-MiniLM-L6-v2 (384 dimensions) and
200 more lines used as queries. For every query the exact 10 nearest neighbours are the ground
truth; recall@10 is the fraction of them an index returns.

Cost is counted in distance computations per query, not in seconds: the count is the same on
every machine and on every run, and it is what the running time is made of.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

from lessons.common.data import cache_dir
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l03_vector_search.embedder import embed, shakespeare_lines
from lessons.m07_rag.l03_vector_search.exact import ExactIndex, recall_at_k
from lessons.m07_rag.l03_vector_search.hnsw import HNSW
from lessons.m07_rag.l03_vector_search.ivf import IVFIndex
from lessons.m07_rag.l03_vector_search.pq import PQIndex, rerank

SEED = 0
N_VECTORS = 10_000
N_QUERIES = 200
EXPERIMENT = "v1"  # bump when run_benchmark or its defaults change


def load_vectors(
    n: int = N_VECTORS, n_queries: int = N_QUERIES, seed: int = SEED
) -> tuple[np.ndarray, np.ndarray, list[str], list[str]]:
    """Embedded Shakespeare: ``(vectors, queries, lines, query_lines)``. Needs MiniLM once."""
    lines = shakespeare_lines(n + n_queries, seed_everything(seed))
    embedded = embed(lines)  # (n + n_queries, 384)
    return embedded[:n], embedded[n:], lines[:n], lines[n:]


# region: measure
def ground_truth(vectors: np.ndarray, queries: np.ndarray, k: int) -> np.ndarray:
    """Ids of the true ``k`` nearest vectors of every query: shape (n_queries, k)."""
    exact = ExactIndex(vectors)
    return np.stack([exact.search(query, k)[0] for query in queries])


def mean_recall(
    search: Callable[[np.ndarray], np.ndarray], queries: np.ndarray, truth: np.ndarray
) -> float:
    """Average recall of ``search(query) -> ids`` over all queries."""
    return float(np.mean([recall_at_k(search(q), t) for q, t in zip(queries, truth)]))


# endregion


def run_benchmark(
    vectors: np.ndarray,
    queries: np.ndarray,
    rng: np.random.Generator,
    *,
    k: int = 10,
    n_lists: int = 100,
    nprobes: Sequence[int] = (1, 2, 3, 5, 8, 12, 20, 35, 60, 100),
    hnsw_Ms: Sequence[int] = (8, 16),
    ef_construction: int = 100,
    efs: Sequence[int] = (10, 15, 20, 30, 50, 80, 120, 200, 400),
    pq_pieces: Sequence[int] = (8, 16, 32, 48, 96),
    pq_centroids: int = 256,
    rerank_depth: int = 100,
    scaling_sizes: Sequence[int] = (500, 1000, 2000, 5000, 10_000),
    scaling_ef: int = 50,
) -> tuple[dict, dict]:
    """Run every experiment. Returns ``(results, indexes)``; the results are plain numbers."""
    n, dim = vectors.shape
    truth = ground_truth(vectors, queries, k)
    per_query = len(queries)
    results: dict = {"n": n, "dim": dim, "n_queries": per_query, "k": k}
    results["exact"] = {"distance_computations": n, "bytes_per_vector": 4 * dim, "recall": 1.0}

    # IVF: one index, swept over nprobe.
    ivf = IVFIndex(vectors, n_lists, rng)
    curve = []
    for nprobe in nprobes:
        ivf.n_dist = 0
        recall = mean_recall(lambda q, p=nprobe: ivf.search(q, k, nprobe=p)[0], queries, truth)
        curve.append(
            {"nprobe": nprobe, "recall": recall, "distance_computations": ivf.n_dist / per_query}
        )
    results["ivf"] = {"n_lists": n_lists, "curve": curve}

    # HNSW: one index per M, swept over ef. The last M also gives the scaling experiment.
    results["hnsw"] = []
    hnsw = None
    for position, M in enumerate(hnsw_Ms):
        is_last = position == len(hnsw_Ms) - 1
        hnsw = HNSW(vectors, rng, M=M, ef_construction=ef_construction)
        scaling = []
        for node in range(n):
            hnsw.insert(node)
            if node + 1 in scaling_sizes and is_last:
                scaling.append(_scaling_point(hnsw, node + 1, queries, k, scaling_ef))
        build_cost = hnsw.n_dist
        curve = []
        for ef in efs:
            hnsw.n_dist = 0
            recall = mean_recall(lambda q, e=ef, h=hnsw: h.search(q, k, ef=e)[0], queries, truth)
            curve.append(
                {"ef": ef, "recall": recall, "distance_computations": hnsw.n_dist / per_query}
            )
        results["hnsw"].append(
            {
                "M": M,
                "M0": hnsw.M0,
                "ef_construction": ef_construction,
                "nodes_per_layer": layer_sizes(hnsw),
                "mean_links_layer0": float(np.mean([len(links[0]) for links in hnsw.links])),
                "build_distance_computations": build_cost,
                "curve": curve,
            }
        )
        if scaling:
            results["scaling"] = {"M": M, "ef": scaling_ef, "points": scaling}

    # PQ: one index per code size. Recall of the raw estimate, and after exact re-ranking.
    curve = []
    pq = None
    for pieces in pq_pieces:
        pq = PQIndex(vectors, pieces, rng, n_centroids=pq_centroids)
        raw = mean_recall(lambda q, pq=pq: pq.search(q, k)[0], queries, truth)
        reranked = mean_recall(
            lambda q, pq=pq: rerank(q, pq.search(q, rerank_depth)[0], vectors, k)[0],
            queries,
            truth,
        )
        curve.append(
            {
                "pieces": pieces,
                "bytes_per_vector": pieces,
                "compression": 4 * dim / pieces,
                "recall": raw,
                "recall_reranked": reranked,
            }
        )
    results["pq"] = {"n_centroids": pq_centroids, "rerank_depth": rerank_depth, "curve": curve}
    return results, {"ivf": ivf, "hnsw": hnsw, "pq": pq, "truth": truth}


def _scaling_point(hnsw: HNSW, size: int, queries: np.ndarray, k: int, ef: int) -> dict:
    """Search the half-built graph: the cost of a query when the index holds ``size`` vectors."""
    truth = ground_truth(hnsw.vectors[:size], queries, k)
    before, hnsw.n_dist = hnsw.n_dist, 0
    recall = mean_recall(lambda q: hnsw.search(q, k, ef=ef)[0], queries, truth)
    cost, hnsw.n_dist = hnsw.n_dist / len(queries), before
    return {"n": size, "exact": size, "hnsw": cost, "recall": recall}


def layer_sizes(hnsw: HNSW) -> list[int]:
    """How many nodes live on layer 0, layer 1, ... (a node on layer l is on every layer below)."""
    levels = np.array(hnsw.levels)
    return [int((levels >= layer).sum()) for layer in range(levels.max() + 1)]


def examples(
    indexes: dict,
    vectors: np.ndarray,
    queries: np.ndarray,
    lines: Sequence[str],
    query_lines: Sequence[str],
    *,
    count: int = 5,
    k: int = 5,
) -> list[dict]:
    """A few queries in words: their true neighbours, and which ones cheap settings find."""
    exact = ExactIndex(vectors)
    out = []
    for query, text in zip(queries[:count], query_lines[:count]):
        ids, distances = exact.search(query, k)
        by_ivf = set(indexes["ivf"].search(query, k, nprobe=1)[0].tolist())
        by_hnsw = set(indexes["hnsw"].search(query, k, ef=10)[0].tolist())
        neighbours = [
            {
                "text": lines[i],
                "similarity": 1.0 - float(d) / 2.0,  # cosine, because the vectors are unit length
                "found_by_ivf_nprobe_1": int(i) in by_ivf,
                "found_by_hnsw_ef_10": int(i) in by_hnsw,
            }
            for i, d in zip(ids, distances)
        ]
        out.append({"query": text, "neighbours": neighbours})
    return out


def cached_benchmark(force: bool = False) -> dict:
    """The full benchmark on the real vectors. Takes minutes, so the result is kept in ``.cache/``.

    The cache file is named after a hash of the index code and of ``EXPERIMENT``, so editing
    an index (or bumping ``EXPERIMENT`` after changing this file) makes the next call measure again.
    """
    folder = Path(__file__).parent
    sources = ["exact.py", "ivf.py", "hnsw.py", "pq.py", "embedder.py"]
    digest = hashlib.sha256(EXPERIMENT.encode())
    for name in sources:
        digest.update((folder / name).read_bytes())
    path = cache_dir() / "m07_rag" / f"l03_benchmark_{digest.hexdigest()[:16]}.json"
    if path.exists() and not force:
        return json.loads(path.read_text(encoding="utf-8"))

    vectors, queries, lines, query_lines = load_vectors()
    results, indexes = run_benchmark(vectors, queries, seed_everything(SEED))
    results["examples"] = examples(indexes, vectors, queries, lines, query_lines)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results), encoding="utf-8")
    return results


def main() -> None:
    results = cached_benchmark(force="--force" in sys.argv)
    n = results["n"]
    print(f"{n:,} vectors, {results['dim']} dimensions, {results['n_queries']} queries, recall@10")
    print(f"\nexact         recall 1.000   {n:>6,} distance computations per query")
    print(f"\nIVF, {results['ivf']['n_lists']} lists")
    for p in results["ivf"]["curve"]:
        cost = p["distance_computations"]
        print(f"  nprobe {p['nprobe']:>4}   recall {p['recall']:.3f}   {cost:>6,.0f}")
    for graph in results["hnsw"]:
        print(f"\nHNSW, M = {graph['M']}, nodes per layer {graph['nodes_per_layer']}")
        for p in graph["curve"]:
            cost = p["distance_computations"]
            print(f"  ef {p['ef']:>8}   recall {p['recall']:.3f}   {cost:>6,.0f}")
    pq = results["pq"]
    print(f"\nPQ, {pq['n_centroids']} centroids per piece (a raw vector takes 1,536 bytes)")
    for p in pq["curve"]:
        print(
            f"  {p['bytes_per_vector']:>3} bytes ({p['compression']:>3.0f}x smaller)   "
            f"recall {p['recall']:.3f}   "
            f"after exact re-ranking of the top {pq['rerank_depth']}: {p['recall_reranked']:.3f}"
        )
    scaling = results["scaling"]
    print(f"\nHNSW cost as the index grows (M = {scaling['M']}, ef = {scaling['ef']})")
    for p in scaling["points"]:
        print(
            f"  n {p['n']:>6,}   exact {p['exact']:>6,}   "
            f"HNSW {p['hnsw']:>5,.0f}   recall {p['recall']:.3f}"
        )
    example = results["examples"][0]
    print(f"\nNearest lines to: {example['query']!r}")
    for neighbour in example["neighbours"][:3]:
        print(f"  {neighbour['similarity']:.3f}  {neighbour['text']}")


if __name__ == "__main__":
    main()
