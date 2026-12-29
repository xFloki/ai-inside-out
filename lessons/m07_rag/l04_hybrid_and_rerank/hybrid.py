"""The whole pipeline: two retrievers, fusion, rerank.

    query ──► BM25  (shared words)  ──┐
          └─► dense (shared meaning) ─┴─► reciprocal rank fusion ─► cross-encoder ─► top k

``HybridSearch`` keeps every intermediate ranking, because the lesson is about comparing them.

    uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.hybrid "Who prepares the food?"
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from lessons.m07_rag.l04_hybrid_and_rerank.bm25 import BM25
from lessons.m07_rag.l04_hybrid_and_rerank.fusion import (
    ranking,
    reciprocal_rank_fusion,
    weighted_score_fusion,
)
from lessons.m07_rag.l04_hybrid_and_rerank.rerank import PairScorer, rerank

Embedder = Callable[[Sequence[str]], np.ndarray]  # texts -> (n, dim) unit-length rows

DEPTH = 20  # how many results each retriever hands to the fusion step
POOL = 20  # how many fused candidates the cross-encoder reads


@dataclass
class SearchResult:
    """Every ranking the pipeline produced for one query, best first, with its scores."""

    bm25: list[int]
    dense: list[int]
    weighted: list[int]
    rrf: list[int]
    rerank: list[int]
    scores: dict[str, dict[int, float]]  # method -> {passage index: score}


class HybridSearch:
    def __init__(self, texts: Sequence[str], embed: Embedder, score_pairs: PairScorer) -> None:
        self.texts = list(texts)
        self.embed = embed
        self.score_pairs = score_pairs
        self.bm25 = BM25(self.texts)
        self.vectors = embed(self.texts)  # (n_passages, dim)

    # region: hybrid
    def search(self, query: str) -> SearchResult:
        # 1. Lexical: BM25. Passages that share no word with the query are not returned at all.
        bm25_scores = self.bm25.scores(query)  # (n_passages,)
        lexical = ranking(bm25_scores, positive_only=True)[:DEPTH]

        # 2. Dense: cosine similarity between the query vector and every passage vector.
        dense_scores = self.vectors @ self.embed([query])[0]  # (n_passages,)
        dense = ranking(dense_scores)[:DEPTH]

        # 3. Fuse the two lists by rank.
        rrf_scores = reciprocal_rank_fusion([lexical, dense])
        fused = list(rrf_scores)

        # 4. Let the cross-encoder re-read the best POOL candidates next to the query.
        reranked, cross_scores = rerank(query, fused, self.texts, self.score_pairs, pool=POOL)
        # endregion

        # For contrast: fusion by normalised score instead of by rank, equal weights.
        weighted_scores = weighted_score_fusion(
            [{i: bm25_scores[i] for i in lexical}, {i: dense_scores[i] for i in dense}],
            weights=[0.5, 0.5],
        )
        return SearchResult(
            bm25=lexical,
            dense=dense,
            weighted=list(weighted_scores),
            rrf=fused,
            rerank=reranked,
            scores={
                "bm25": {i: float(bm25_scores[i]) for i in lexical},
                "dense": {i: float(dense_scores[i]) for i in dense},
                "weighted": weighted_scores,
                "rrf": rrf_scores,
                "rerank": cross_scores,
            },
        )


def main() -> None:
    from lessons.m07_rag.l04_hybrid_and_rerank.corpus import load_passages
    from lessons.m07_rag.l04_hybrid_and_rerank.embedder import embed
    from lessons.m07_rag.l04_hybrid_and_rerank.rerank import cross_encoder_scores

    query = " ".join(sys.argv[1:]) or "Who prepares the food?"
    passages = load_passages()
    engine = HybridSearch([p.search_text for p in passages], embed, cross_encoder_scores)
    result = engine.search(query)
    print(f"query: {query}\n")
    for method in ("bm25", "dense", "rrf", "rerank"):
        print(f"{method}:")
        for position, i in enumerate(getattr(result, method)[:3], start=1):
            score = result.scores[method][i]
            print(f"  {position}. {score:8.4f}  [{passages[i].id}] {passages[i].text[:70]}...")
        print()


if __name__ == "__main__":
    main()
