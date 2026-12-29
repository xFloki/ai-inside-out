"""Step 2 of the app: find the chunks worth showing to the model.

Two rankings of the same chunks, one by meaning (dense vectors) and one by shared words
(BM25), merged with reciprocal rank fusion. Each part is explained in its own lesson of
the RAG module; here they are as short as they can be.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

from lessons.m13_capstones.c01_chat_with_your_documents.ingest import Embedder, Index

RRF_K = 60


def tokenize(text: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:-[^\W_]+)*", text.lower())  # letters of any alphabet


# region: bm25
class BM25:
    """Okapi BM25: rare words count more, repeated words count less, long chunks are not favored."""

    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.counts = [Counter(tokenize(text)) for text in texts]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.mean_length = sum(self.lengths) / len(self.lengths)
        n = len(texts)
        df = Counter(word for c in self.counts for word in c)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    def scores(self, query: str) -> np.ndarray:
        out = np.zeros(len(self.counts))
        for word in set(tokenize(query)):
            idf = self.idf.get(word)
            if idf is None:
                continue
            for i, (counts, length) in enumerate(zip(self.counts, self.lengths)):
                tf = counts[word]
                norm = self.k1 * (1 - self.b + self.b * length / self.mean_length)
                out[i] += idf * tf * (self.k1 + 1) / (tf + norm)
        return out


# endregion


@dataclass(frozen=True)
class Hit:
    chunk: int  # chunk id
    score: float  # fused score
    dense_rank: int | None  # 1 = best; None when outside the dense candidates
    bm25_rank: int | None


# region: hybrid
def top(scores: np.ndarray, n: int) -> list[int]:
    return [int(i) for i in np.argsort(-scores, kind="stable")[:n]]


def reciprocal_rank_fusion(rankings: list[list[int]], k: int = RRF_K) -> dict[int, float]:
    """Each ranking gives a chunk 1 / (k + rank). Chunks near the top of several rankings win."""
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, start=1):
            fused[chunk] = fused.get(chunk, 0.0) + 1.0 / (k + rank)
    return fused


class Retriever:
    def __init__(self, index: Index, embed: Embedder) -> None:
        self.index = index
        self.embed = embed
        self.bm25 = BM25([c.indexed_text for c in index.chunks])

    def dense(self, query: str, n: int) -> list[int]:
        return top(self.index.vectors @ self.embed([query])[0], n)

    def keyword(self, query: str, n: int) -> list[int]:
        scores = self.bm25.scores(query)
        return [i for i in top(scores, n) if scores[i] > 0]

    def search(self, query: str, k: int = 4, candidates: int = 20) -> list[Hit]:
        dense = self.dense(query, candidates)
        keyword = self.keyword(query, candidates)
        fused = reciprocal_rank_fusion([dense, keyword])
        best = sorted(fused, key=lambda chunk: (-fused[chunk], chunk))[:k]
        rank_in = lambda ranking, c: ranking.index(c) + 1 if c in ranking else None  # noqa: E731
        return [Hit(c, fused[c], rank_in(dense, c), rank_in(keyword, c)) for c in best]


# endregion
