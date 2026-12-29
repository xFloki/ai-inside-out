"""Combine the result lists of several retrievers into one.

``reciprocal_rank_fusion`` looks only at positions: a document earns 1 / (k + rank) from every
list it appears in. It needs no score calibration, which is why it is the default way to join a
lexical and a dense retriever. The constant k = 60 is the value Cormack, Clarke and Büttcher
used in the 2009 paper that introduced the method; they report that results change little
around it.

``weighted_score_fusion`` uses the scores themselves, rescaled to [0, 1] per retriever. It can
do better when tuned, and worse when one retriever's scores are bunched together.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np


def ranking(scores: np.ndarray, *, positive_only: bool = False) -> list[int]:
    """Document indices from best to worst. Ties keep index order, so results are reproducible."""
    order = np.argsort(-np.asarray(scores), kind="stable")
    if positive_only:
        order = order[np.asarray(scores)[order] > 0]
    return [int(i) for i in order]


# region: rrf
def reciprocal_rank_fusion(rankings: Sequence[Sequence[int]], k: int = 60) -> dict[int, float]:
    """Fused score per document: the sum of 1 / (k + rank) over the lists that contain it.

    Ranks start at 1. A document missing from a list gets nothing from that list.
    The result is ordered from best to worst.
    """
    fused: dict[int, float] = {}
    for one_ranking in rankings:
        for rank, doc in enumerate(one_ranking, start=1):
            fused[doc] = fused.get(doc, 0.0) + 1.0 / (k + rank)
    return dict(sorted(fused.items(), key=lambda item: (-item[1], item[0])))


# endregion


# region: weighted
def weighted_score_fusion(
    scores: Sequence[Mapping[int, float]], weights: Sequence[float]
) -> dict[int, float]:
    """Weighted sum of min-max normalized scores. ``scores[i]`` maps document -> raw score.

    Each retriever's scores are rescaled so its best candidate gets 1 and its worst gets 0.
    A document a retriever did not return counts as 0 for that retriever.
    """
    fused: dict[int, float] = {}
    for one_retriever, weight in zip(scores, weights):
        low, high = min(one_retriever.values()), max(one_retriever.values())
        span = (high - low) or 1.0
        for doc, score in one_retriever.items():
            fused[doc] = fused.get(doc, 0.0) + weight * (score - low) / span
    return dict(sorted(fused.items(), key=lambda item: (-item[1], item[0])))


# endregion
