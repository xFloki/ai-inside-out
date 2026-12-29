"""The retrieval metrics with scikit-learn, to check the from-scratch versions.

    uv run python -m lessons.m07_rag.l07_evaluating_rag.with_libraries

scikit-learn has no function called MRR, but when every question has exactly one
relevant chunk, ``label_ranking_average_precision_score`` computes the same number:
the average of 1 / rank of the relevant item. It wants a score for every chunk, so the
ranking is turned into scores first.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import label_ranking_average_precision_score, top_k_accuracy_score

from lessons.m07_rag.l07_evaluating_rag.metrics import mean, recall_at_k, reciprocal_rank


# region: library
def mrr_with_sklearn(scores: np.ndarray, relevant: np.ndarray) -> float:
    """``scores``: (n_questions, n_chunks). ``relevant``: index of the one relevant chunk per question."""
    truth = np.zeros_like(scores, dtype=int)
    truth[np.arange(len(relevant)), relevant] = 1
    return float(label_ranking_average_precision_score(truth, scores))


def recall_at_k_with_sklearn(scores: np.ndarray, relevant: np.ndarray, k: int) -> float:
    labels = np.arange(scores.shape[1])
    return float(top_k_accuracy_score(relevant, scores, k=k, labels=labels))


# endregion


def from_scratch(scores: np.ndarray, relevant: np.ndarray, k: int) -> tuple[float, float]:
    """The same two numbers with this lesson's ``metrics.py``."""
    hits = [list(np.argsort(-row, kind="stable") == gold) for row, gold in zip(scores, relevant)]
    return mean([reciprocal_rank(h) for h in hits]), mean([recall_at_k(h, k) for h in hits])


def main() -> None:
    from lessons.common.seeds import seed_everything

    rng = seed_everything(0)
    scores = rng.normal(size=(46, 209))  # 46 questions, 209 chunks, random scores
    relevant = rng.integers(0, 209, size=46)
    scores[np.arange(46), relevant] += 2.0  # make the relevant chunk usually score high
    mrr, recall = from_scratch(scores, relevant, k=3)
    print(f"from scratch   MRR {mrr:.4f}   recall@3 {recall:.4f}")
    print(
        f"scikit-learn   MRR {mrr_with_sklearn(scores, relevant):.4f}   "
        f"recall@3 {recall_at_k_with_sklearn(scores, relevant, 3):.4f}"
    )


if __name__ == "__main__":
    main()
