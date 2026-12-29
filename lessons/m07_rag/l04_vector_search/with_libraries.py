"""The same searches with real libraries.

    uv run python -m lessons.m07_rag.l04_vector_search.with_libraries

Part 1 always runs: scikit-learn's brute-force search must agree with ours exactly.

Part 2 needs FAISS or hnswlib, which are not dependencies of this repository. If one of them
is installed, the script builds an HNSW index with the same M, ef_construction and ef as ours
and compares recall. If not, it prints how to install them:

    uv pip install faiss-cpu hnswlib

The data are random clustered vectors, so this script needs no model download.
"""

from __future__ import annotations

import importlib.util

import numpy as np
from sklearn.neighbors import NearestNeighbors

from lessons.common.seeds import seed_everything
from lessons.m07_rag.l04_vector_search.exact import ExactIndex, recall_at_k
from lessons.m07_rag.l04_vector_search.hnsw import HNSW

M, EF_CONSTRUCTION, EF, K = 16, 100, 12, 10


def clustered_vectors(rng: np.random.Generator, n: int, dim: int = 32) -> np.ndarray:
    """Unit vectors around 20 random centers: easier than pure noise, like real embeddings."""
    centers = rng.normal(size=(20, dim))
    vectors = centers[rng.integers(0, 20, size=n)] + 0.6 * rng.normal(size=(n, dim))
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors.astype(np.float32)


# region: sklearn
def sklearn_exact(vectors: np.ndarray, queries: np.ndarray, k: int) -> np.ndarray:
    """Exact search with scikit-learn. Returns ids, shape (n_queries, k)."""
    index = NearestNeighbors(n_neighbors=k, algorithm="brute", metric="euclidean").fit(vectors)
    return index.kneighbors(queries, return_distance=False)


# endregion


# region: faiss
def faiss_hnsw(vectors: np.ndarray, queries: np.ndarray, k: int) -> np.ndarray:
    """HNSW with FAISS. ``IndexHNSWFlat`` stores full vectors and compares by L2 distance."""
    import faiss

    index = faiss.IndexHNSWFlat(vectors.shape[1], M)
    index.hnsw.efConstruction = EF_CONSTRUCTION
    index.add(vectors)
    index.hnsw.efSearch = EF
    _, ids = index.search(queries, k)
    return ids


def faiss_ivfpq(vectors: np.ndarray, queries: np.ndarray, k: int) -> np.ndarray:
    """IVF and PQ combined, the classic memory-saving index: 32 lists, 8 pieces of 6 bits per vector."""
    import faiss

    index = faiss.index_factory(vectors.shape[1], "IVF32,PQ8x6")
    index.train(vectors)  # k-means for the lists and for the codebooks
    index.add(vectors)
    index.nprobe = 8
    _, ids = index.search(queries, k)
    return ids


# endregion


# region: hnswlib
def hnswlib_hnsw(vectors: np.ndarray, queries: np.ndarray, k: int) -> np.ndarray:
    """HNSW with hnswlib, the reference implementation by the authors of the paper."""
    import hnswlib

    index = hnswlib.Index(space="l2", dim=vectors.shape[1])
    index.init_index(max_elements=len(vectors), M=M, ef_construction=EF_CONSTRUCTION)
    index.add_items(vectors)
    index.set_ef(EF)
    ids, _ = index.knn_query(queries, k=k)
    return ids


# endregion


def mean_recall(found: np.ndarray, truth: np.ndarray) -> float:
    return float(np.mean([recall_at_k(f, t) for f, t in zip(found, truth)]))


def main() -> None:
    rng = seed_everything(0)
    data = clustered_vectors(rng, 3100)  # one draw, so the queries come from the same clusters
    vectors, queries = data[:3000], data[3000:]

    exact = ExactIndex(vectors)
    ours = np.stack([exact.search(q, K)[0] for q in queries])
    theirs = sklearn_exact(vectors, queries, K)
    print(f"exact search: ours and scikit-learn agree on {np.mean(ours == theirs):.0%} of the ids")

    hnsw = HNSW.build(vectors, rng, M=M, ef_construction=EF_CONSTRUCTION)
    found = np.stack([hnsw.search(q, K, ef=EF)[0] for q in queries])
    print(f"HNSW from scratch (M={M}, ef={EF}): recall@{K} = {mean_recall(found, ours):.3f}")

    libraries = {
        "faiss": [
            ("FAISS IndexHNSWFlat", faiss_hnsw),
            ("FAISS IVF32,PQ8x6, nprobe 8", faiss_ivfpq),
        ],
        "hnswlib": [("hnswlib", hnswlib_hnsw)],
    }
    for package, runs in libraries.items():
        if importlib.util.find_spec(package) is None:
            print(f"{package} is not installed (uv pip install faiss-cpu hnswlib): skipped")
            continue
        for label, search in runs:
            recall = mean_recall(search(vectors, queries, K), ours)
            print(f"{label}: recall@{K} = {recall:.3f}")


if __name__ == "__main__":
    main()
