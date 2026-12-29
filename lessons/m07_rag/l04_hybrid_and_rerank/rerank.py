"""Rerank a short list with a cross-encoder.

A bi-encoder (the dense retriever) embeds the query and the passage separately and compares
two vectors. A cross-encoder reads the query and the passage together, as one input, and
outputs a single relevance score. It sees every query word next to every passage word, so
it judges better, but it must run once per (query, passage) pair, so it only ever sees the
few candidates that cheaper retrievers found.

The model is ``cross-encoder/ms-marco-MiniLM-L6-v2`` (22.7 million parameters, Apache-2.0),
trained on the MS MARCO passage ranking data. It downloads about 90 MB on first use.
Scores are cached under ``.cache/`` so that a second run is instant.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Sequence

import numpy as np

from lessons.common.data import cache_dir

MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L6-v2"

# (query, passages) -> one relevance score per passage, higher is better
PairScorer = Callable[[str, Sequence[str]], np.ndarray]

_model = None


def cross_encoder_scores(query: str, passages: Sequence[str]) -> np.ndarray:
    """Relevance logit of each passage for ``query``. Shape (len(passages),), float32."""
    passages = list(passages)
    key = hashlib.sha256("\x1e".join([MODEL_NAME, query, *passages]).encode()).hexdigest()[:24]
    path = cache_dir() / "m07_rag" / "rerank" / f"{key}.npy"
    if path.exists():
        return np.load(path)

    global _model
    if _model is None:
        from sentence_transformers import CrossEncoder  # slow import, so do it lazily

        _model = CrossEncoder(MODEL_NAME, device="cpu")
    scores = _model.predict([(query, passage) for passage in passages])  # (n,)
    scores = np.asarray(scores, dtype=np.float32)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, scores)
    return scores


# region: rerank
def rerank(
    query: str,
    candidates: Sequence[int],
    texts: Sequence[str],
    score_pairs: PairScorer,
    pool: int = 20,
) -> tuple[list[int], dict[int, float]]:
    """Re-order the first ``pool`` candidates by cross-encoder score; the rest keep their order.

    Returns the new ranking and the score of every reranked candidate.
    """
    head, tail = list(candidates[:pool]), list(candidates[pool:])
    scores = score_pairs(query, [texts[i] for i in head])  # (len(head),)
    order = np.argsort(-np.asarray(scores), kind="stable")
    reranked = [head[i] for i in order]
    return reranked + tail, {head[i]: float(scores[i]) for i in order}


# endregion
