"""The retrieval half of the app with real libraries.

    uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.with_libraries

sentence-transformers does the dense ranking and scikit-learn's TF-IDF stands in for
BM25 (a close relative: it also weighs rare words more, but it normalizes length in
another way and does not saturate repeated words). The fusion is the same three lines either way.
"""

from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from lessons.m13_capstones.c01_chat_with_your_documents.retrieve import reciprocal_rank_fusion


# region: library
def keyword_ranking(texts: list[str], query: str, n: int = 20) -> list[int]:
    """Rank ``texts`` by TF-IDF similarity to ``query`` with scikit-learn."""
    vectorizer = TfidfVectorizer()
    matrix = vectorizer.fit_transform(texts)  # (n_texts, n_words), sparse, unit-length rows
    scores = (matrix @ vectorizer.transform([query]).T).toarray().ravel()
    return [int(i) for i in np.argsort(-scores, kind="stable")[:n] if scores[i] > 0]


def dense_ranking(texts: list[str], query: str, n: int = 20) -> list[int]:
    """Rank ``texts`` by embedding similarity with sentence-transformers."""
    from sentence_transformers import SentenceTransformer, util

    encoder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    vectors = encoder.encode(texts, normalize_embeddings=True)
    hits = util.semantic_search(encoder.encode(query), vectors, top_k=n)[0]
    return [hit["corpus_id"] for hit in hits]


def hybrid(texts: list[str], query: str, k: int = 4) -> list[int]:
    fused = reciprocal_rank_fusion([dense_ranking(texts, query), keyword_ranking(texts, query)])
    return sorted(fused, key=lambda i: (-fused[i], i))[:k]


# endregion


def main() -> None:
    from lessons.m13_capstones.c01_chat_with_your_documents.app import HANDBOOK
    from lessons.m13_capstones.c01_chat_with_your_documents.ingest import (
        chunk_document,
        load_folder,
    )

    pieces = [p for name, text in load_folder(HANDBOOK).items() for p in chunk_document(name, text)]
    texts = [f"{headings}\n{text}" for _, headings, text in pieces]
    query = "What should I do when the dashboard shows E-520?"
    print(query)
    for i in hybrid(texts, query):
        print(f"  {pieces[i][1]}: {pieces[i][2][:70]}…")


if __name__ == "__main__":
    main()
