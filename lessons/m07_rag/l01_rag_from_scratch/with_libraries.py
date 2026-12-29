"""The retrieval half of the pipeline with real libraries.

``rag.py`` spells out every step. In a project you would lean on libraries for the two
expensive ones: a sentence-embedding model from ``sentence-transformers`` and a nearest
neighbour search. Both searches below return exactly what ``rag.top_k`` returns, which the
tests check.

    uv run python -m lessons.m07_rag.l01_rag_from_scratch.with_libraries
"""

from __future__ import annotations

import numpy as np

from lessons.m07_rag.l01_rag_from_scratch.corpus import load_documents
from lessons.m07_rag.l01_rag_from_scratch.rag import chunk_corpus


# region: libraries
def search_sentence_transformers(query: np.ndarray, vectors: np.ndarray, k: int) -> list[int]:
    """Top ``k`` with the helper that ships with sentence-transformers."""
    from sentence_transformers import util

    hits = util.semantic_search(query[None, :], vectors, top_k=k)[0]  # cosine by default
    return [hit["corpus_id"] for hit in hits]


def search_scikit_learn(query: np.ndarray, vectors: np.ndarray, k: int) -> list[int]:
    """Top ``k`` with scikit-learn's exact nearest-neighbour index."""
    from sklearn.neighbors import NearestNeighbors

    index = NearestNeighbors(n_neighbors=k, metric="cosine", algorithm="brute").fit(vectors)
    _, neighbours = index.kneighbors(query[None, :])  # (1, k), nearest first
    return [int(i) for i in neighbours[0]]


def main() -> None:
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    chunks = chunk_corpus(load_documents())
    vectors = model.encode([chunk.text for chunk in chunks], normalize_embeddings=True)
    question = "How near may I go to a baby seal?"
    query = model.encode([question], normalize_embeddings=True)[0]

    print(f"Question: {question}")
    print("sentence-transformers:", search_sentence_transformers(query, vectors, k=4))
    print("scikit-learn:         ", search_scikit_learn(query, vectors, k=4))
    best = chunks[search_scikit_learn(query, vectors, k=1)[0]]
    print(f"Best chunk, from '{best.title}': {' '.join(best.text.split())[:90]}...")


# endregion


if __name__ == "__main__":
    main()
