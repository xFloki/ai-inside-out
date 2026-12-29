"""The same pipeline with real libraries: sentence-transformers does the two neural steps.

    uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.with_libraries "Who prepares the food?"

``SentenceTransformer.encode`` and ``util.semantic_search`` replace our embedder and the
matrix product. ``CrossEncoder.rank`` replaces our rerank function. The lexical side stays
our own ``BM25`` class, because this repository installs no BM25 library; in a project you
would take it from your search engine (Elasticsearch, OpenSearch and Lucene score with BM25
by default) or from a package such as ``bm25s`` or ``rank_bm25``.
"""

from __future__ import annotations

import sys

from sentence_transformers import CrossEncoder, SentenceTransformer, util

from lessons.m07_rag.l04_hybrid_and_rerank.bm25 import BM25
from lessons.m07_rag.l04_hybrid_and_rerank.corpus import load_passages
from lessons.m07_rag.l04_hybrid_and_rerank.fusion import ranking, reciprocal_rank_fusion


def main() -> None:
    query = " ".join(sys.argv[1:]) or "Who prepares the food?"
    passages = load_passages()
    texts = [p.search_text for p in passages]

    # region: libraries
    bi_encoder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L6-v2", device="cpu")

    # Offline, once: embed every passage and build the lexical index.
    passage_vectors = bi_encoder.encode(texts, normalize_embeddings=True)  # (114, 384)
    bm25 = BM25(texts)

    # Online, per query: two retrievers, each returning its top 20.
    query_vector = bi_encoder.encode(query, normalize_embeddings=True)  # (384,)
    hits = util.semantic_search(query_vector, passage_vectors, top_k=20)[0]
    dense = [hit["corpus_id"] for hit in hits]
    lexical = ranking(bm25.scores(query), positive_only=True)[:20]

    # Fuse by rank, then let the cross-encoder re-read the 20 best candidates.
    fused = list(reciprocal_rank_fusion([lexical, dense]))[:20]
    reranked = cross_encoder.rank(query, [texts[i] for i in fused], top_k=3)
    # endregion

    print(f"query: {query}\n")
    for position, item in enumerate(reranked, start=1):
        passage = passages[fused[item["corpus_id"]]]
        print(f"{position}. {item['score']:7.3f}  [{passage.id}] {passage.text[:80]}...")


if __name__ == "__main__":
    main()
