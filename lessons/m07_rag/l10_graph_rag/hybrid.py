"""The search the graph has to beat: BM25 and embeddings, merged by rank.

A short version of the lesson "Hybrid search and reranking", which explains each part. Same
tokenizer, same constants, same embedding model.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Sequence

import numpy as np

Embedder = Callable[[Sequence[str]], np.ndarray]  # texts -> (n, dim) rows of length 1
DEPTH = 20  # how many results each list hands to the fusion


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def bm25_scores(query: str, texts: Sequence[str], k1: float = 1.2, b: float = 0.75) -> np.ndarray:
    """BM25 score of every text for ``query``. Shape (n_texts,)."""
    counts = [Counter(words(text)) for text in texts]
    lengths = np.array([sum(c.values()) for c in counts])  # (n_texts,)
    scores = np.zeros(len(texts))
    for word in set(words(query)):
        has = np.array([c[word] for c in counts], dtype=float)  # (n_texts,)
        df = int((has > 0).sum())
        idf = math.log(1 + (len(texts) - df + 0.5) / (df + 0.5))
        scores += idf * has * (k1 + 1) / (has + k1 * (1 - b + b * lengths / lengths.mean()))
    return scores


def ranked(scores: np.ndarray, *, positive_only: bool = False) -> list[int]:
    """Positions from best to worst. Ties keep their order, so results repeat exactly."""
    order = np.argsort(-scores, kind="stable")
    return [int(i) for i in order if not positive_only or scores[i] > 0]


def fuse(*rankings: Sequence[int], k: int = 60) -> list[int]:
    """Reciprocal rank fusion: 1 / (k + rank) from every list a chunk is in."""
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, start=1):
            score[chunk] = score.get(chunk, 0.0) + 1 / (k + rank)
    return sorted(score, key=lambda chunk: (-score[chunk], chunk))


class HybridSearch:
    def __init__(self, texts: Sequence[str], embed: Embedder) -> None:
        self.texts = list(texts)
        self.embed = embed
        self.vectors = embed(self.texts)  # (n_texts, dim)

    def search(self, query: str) -> list[int]:
        by_words = ranked(bm25_scores(query, self.texts), positive_only=True)[:DEPTH]
        by_meaning = ranked(self.vectors @ self.embed([query])[0])[:DEPTH]
        return fuse(by_words, by_meaning)


# (query, texts) -> one relevance score per text, higher is better
PairScorer = Callable[[str, Sequence[str]], np.ndarray]


def rerank(
    query: str, ranking: Sequence[int], texts: Sequence[str], score_pairs: PairScorer
) -> list[int]:
    """Let a cross-encoder read the question next to each of the best 20 texts, and sort again."""
    pool = list(ranking[:DEPTH])
    return [pool[i] for i in ranked(score_pairs(query, [texts[i] for i in pool]))]
