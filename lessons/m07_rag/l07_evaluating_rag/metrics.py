"""The metrics, each one a few lines of arithmetic.

Retrieval metrics look only at the ranked list of chunks. Answer metrics look only at
the text of the answer, next to the context it was given or next to a reference answer.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "to",
        "was",
        "were",
        "will",
        "with",
        "this",
        "these",
        "those",
        "not",
        "no",
        "can",
        "may",
        "must",
        "you",
        "your",
        "i",
        "my",
        "we",
        "our",
        "they",
        "their",
        "there",
        "which",
        "who",
        "what",
        "when",
        "where",
        "how",
        "do",
        "does",
        "did",
        "than",
        "then",
        "so",
        "if",
        "but",
        "about",
        "into",
        "after",
        "before",
    ]
)


# region: retrieval
def first_relevant_rank(relevant: Sequence[bool]) -> int | None:
    """Position (1 = top) of the first relevant result, or None when there is none."""
    for position, is_hit in enumerate(relevant, start=1):
        if is_hit:
            return position
    return None


def recall_at_k(relevant: Sequence[bool], k: int, n_relevant: int = 1) -> float:
    """Share of the relevant chunks that appear in the top ``k`` results."""
    return sum(relevant[:k]) / n_relevant


def reciprocal_rank(relevant: Sequence[bool]) -> float:
    """1 / rank of the first relevant result: 1, 1/2, 1/3 … and 0 when it is missing."""
    rank = first_relevant_rank(relevant)
    return 0.0 if rank is None else 1.0 / rank


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


# endregion


def precision_at_k(relevant: Sequence[bool], k: int) -> float:
    """Share of the top ``k`` results that are relevant."""
    return sum(relevant[:k]) / k


# region: groundedness
def content_words(text: str) -> list[str]:
    """Lower-cased words and numbers, without the words that carry no content."""
    return [w for w in re.findall(r"[a-z0-9]+(?:[.:][0-9]+)?", text.lower()) if w not in STOPWORDS]


def groundedness(answer: str, context: str) -> float:
    """Share of the answer's content words that also occur in the context.

    A cheap stand-in for faithfulness that needs no model. It sees copied words, not
    meaning: "the ferry does not sail on Fridays" scores as high as "the ferry does sail on Fridays".
    """
    words = content_words(answer)
    if not words:
        return 1.0
    known = set(content_words(context))
    return sum(w in known for w in words) / len(words)


# endregion


# region: correctness
ABSTAIN = "The handbook does not say."


def abstained(answer: str) -> bool:
    """True when the answer is the agreed way of saying "I do not know"."""
    return "does not say" in answer.lower()


def matches_keys(answer: str, keys: Sequence[Sequence[str]]) -> bool:
    """Rule-based correctness: every group of ``keys`` has one alternative in the answer.

    ``[["wednesday"], ["sunday"]]`` needs both words. ``[["19:00", "7 pm"]]`` needs either.
    """
    text = answer.lower()

    def has(key: str) -> bool:
        return re.search(rf"(?<![a-z0-9]){re.escape(key)}(?![0-9])", text) is not None

    return all(any(has(key) for key in group) for group in keys)


# endregion


def split_claims(answer: str) -> list[str]:
    """The sentences of an answer. Each one is judged on its own."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", answer.strip()) if s.strip()]
