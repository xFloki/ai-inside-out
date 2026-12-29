"""Score retrieval against the question set.

Every answerable question quotes the sentence of the handbook that answers it (its
``evidence``). A chunk is *relevant* when it contains that quote in full, so retrieval can be
scored without a human in the loop: the hit rate at k is the share of questions for which at
least one relevant chunk is among the k retrieved.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from lessons.m07_rag.l01_rag_from_scratch.corpus import Question
from lessons.m07_rag.l01_rag_from_scratch.rag import Chunk, cosine_scores, top_k


def relevant_chunks(question: Question, chunks: Sequence[Chunk]) -> list[int]:
    """Ids of the chunks that contain the whole evidence quote (none for unanswerable questions)."""
    if question.evidence is None:
        return []
    quote = " ".join(question.evidence.split())
    return [
        chunk.id
        for chunk in chunks
        if chunk.doc == question.doc and quote in " ".join(chunk.text.split())
    ]


def hit_rate(
    questions: Sequence[Question],
    chunks: Sequence[Chunk],
    chunk_vectors: np.ndarray,
    question_vectors: np.ndarray,
    k: int,
) -> float:
    """Share of answerable questions with a relevant chunk in their top ``k``."""
    hits, answerable = 0, 0
    for question, vector in zip(questions, question_vectors):
        relevant = set(relevant_chunks(question, chunks))
        if question.evidence is None:
            continue
        answerable += 1
        retrieved = top_k(cosine_scores(vector, chunk_vectors), k)
        hits += bool(relevant & {int(i) for i in retrieved})
    return hits / answerable
