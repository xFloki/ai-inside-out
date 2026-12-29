"""Score a chunking by what retrieval finds with it.

Every answerable question of the Skerra handbook names its document and quotes the sentence
that answers it (the evidence). So for any chunking we can ask, with no human in the loop:

    is there a chunk that contains the whole evidence?     if not, chunking cut it in two
    at which rank does retrieval return that chunk?        1 is best

and summarize the ranks of all 46 questions as recall@k and MRR.

Run the comparison from the repository root (downloads all-MiniLM-L6-v2 on first use):

    uv run python -m lessons.m07_rag.l02_chunking.evaluate
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from lessons.m07_rag.l02_chunking import embedder
from lessons.m07_rag.l02_chunking.chunkers import CHUNKERS, Chunk, n_words
from lessons.m07_rag.l02_chunking.corpus import Document, Question, load_documents, load_questions

Embed = Callable[[Sequence[str]], np.ndarray]


def chunk_corpus(
    documents: list[Document], strategy: str, size: int, overlap: int
) -> list[tuple[str, Chunk]]:
    """Chunk every document. Returns (document id, chunk) pairs: the index retrieval searches."""
    chunker = CHUNKERS[strategy]
    return [(doc.id, chunk) for doc in documents for chunk in chunker(doc.text, size, overlap)]


# region: relevance
def relevant_chunks(
    question: Question, documents: dict[str, Document], index: list[tuple[str, Chunk]]
) -> np.ndarray:
    """One boolean per chunk: does it contain the whole evidence quote of this question?"""
    start = documents[question.doc].text.index(question.evidence)
    end = start + len(question.evidence)
    return np.array([doc == question.doc and c.start <= start and end <= c.end for doc, c in index])


def first_relevant_rank(scores: np.ndarray, relevant: np.ndarray) -> int | None:
    """Rank (1 = best) of the best-scored relevant chunk, or None when no chunk is relevant."""
    order = np.argsort(-scores, kind="stable")  # chunk indices, best first
    hits = np.flatnonzero(relevant[order])
    return int(hits[0]) + 1 if len(hits) else None


# endregion


# region: metrics
def recall_at_k(ranks: list[int | None], k: int) -> float:
    """Share of questions whose evidence is among the first k results."""
    return sum(rank is not None and rank <= k for rank in ranks) / len(ranks)


def mrr(ranks: list[int | None]) -> float:
    """Mean reciprocal rank: 1 for rank 1, 1/2 for rank 2, …, 0 when the evidence is not found."""
    return sum(1 / rank for rank in ranks if rank is not None) / len(ranks)


# endregion


# region: rank_evidence
def rank_evidence(
    documents: list[Document],
    questions: list[Question],
    index: list[tuple[str, Chunk]],
    embed: Embed = embedder.embed,
) -> tuple[list[int | None], np.ndarray]:
    """Retrieve for every question. Returns the rank of each evidence and all the scores."""
    chunk_vectors = embed([chunk.embed_text for _, chunk in index])  # (n_chunks, d)
    question_vectors = embed([q.question for q in questions])  # (n_questions, d)
    scores = question_vectors @ chunk_vectors.T  # (n_questions, n_chunks) cosine similarity

    by_id = {doc.id: doc for doc in documents}
    ranks = [
        first_relevant_rank(scores[i], relevant_chunks(question, by_id, index))
        for i, question in enumerate(questions)
    ]
    return ranks, scores


# endregion


def evaluate(
    documents: list[Document],
    questions: list[Question],
    strategy: str,
    size: int,
    overlap: int,
    embed: Embed = embedder.embed,
    count_tokens: Callable[[str], int] | None = None,
    max_tokens: int = embedder.MAX_TOKENS,
) -> dict:
    """Chunk the corpus one way, retrieve for every question, and measure."""
    index = chunk_corpus(documents, strategy, size, overlap)
    ranks, scores = rank_evidence(documents, questions, index, embed)
    words = np.array([n_words(chunk.embed_text) for _, chunk in index])  # heading path included
    top3 = np.argsort(-scores, axis=1, kind="stable")[:, :3]  # (n_questions, 3)
    over_limit = None
    if count_tokens is not None:
        tokens = [count_tokens(chunk.embed_text) for _, chunk in index]
        over_limit = sum(t > max_tokens - 2 for t in tokens) / len(tokens)  # 2 special tokens
    return {
        "recall_at_1": recall_at_k(ranks, 1),
        "recall_at_3": recall_at_k(ranks, 3),
        "recall_at_5": recall_at_k(ranks, 5),
        "mrr": mrr(ranks),
        # share of questions whose evidence is in no chunk at all: chunking cut it in two
        "cut": sum(rank is None for rank in ranks) / len(ranks),
        "n_chunks": len(index),
        "mean_words": float(words.mean()),
        # words the language model would have to read if you passed it the top 3 chunks
        "context_words_at_3": float(words[top3].sum(axis=1).mean()),
        # words stored in the index per word of the corpus (above 1 because of overlap)
        "redundancy": float(words.sum() / sum(n_words(doc.text) for doc in documents)),
        # share of chunks longer than the embedding model can read (None without a tokenizer)
        "over_limit": over_limit,
        "ranks": ranks,
        "top1": [index[i] for i in top3[:, 0]],
    }


def overlap_words(size: int, fraction: float) -> int:
    """The sweep sets overlap as a fraction of the size, so every size gets comparable settings."""
    return round(size * fraction)


def sweep(
    documents: list[Document],
    questions: list[Question],
    sizes: Sequence[int],
    overlaps: Sequence[float],
    embed: Embed = embedder.embed,
    count_tokens: Callable[[str], int] | None = None,
) -> dict[tuple[str, int, float], dict]:
    """Evaluate every combination of strategy, size and overlap fraction."""
    grid = [(s, size, f) for s in CHUNKERS for size in sizes for f in overlaps]
    # Embed every distinct chunk once, in one batch, so the per-text cache is filled up front.
    texts = {q.question for q in questions}
    for strategy, size, fraction in grid:
        index = chunk_corpus(documents, strategy, size, overlap_words(size, fraction))
        texts.update(chunk.embed_text for _, chunk in index)
    embed(sorted(texts))
    return {
        (strategy, size, fraction): evaluate(
            documents,
            questions,
            strategy,
            size,
            overlap_words(size, fraction),
            embed,
            count_tokens,
        )
        for strategy, size, fraction in grid
    }


# region: truncation
def truncation_experiment(
    documents: list[Document],
    questions: list[Question],
    embed_with_limit: Callable[[Sequence[str], int], np.ndarray],
    visible_chars: Callable[[str, int], int],
    limits: Sequence[int],
) -> list[dict]:
    """One chunk per page, embedded by a model that reads only the first ``limit`` tokens.

    ``visible_chars(text, limit)`` says how many characters of ``text`` those tokens cover.
    Questions are split by whether the model could see their evidence at all.
    """
    index = [(doc.id, Chunk(0, len(doc.text), doc.text)) for doc in documents]
    by_id = {doc.id: doc for doc in documents}
    results = []
    for limit in limits:
        chunk_vectors = embed_with_limit([doc.text for doc in documents], limit)
        question_vectors = embed_with_limit([q.question for q in questions], limit)
        scores = question_vectors @ chunk_vectors.T  # (n_questions, n_documents)
        ranks, seen = [], []
        for i, question in enumerate(questions):
            text = by_id[question.doc].text
            evidence_end = text.index(question.evidence) + len(question.evidence)
            seen.append(evidence_end <= visible_chars(text, limit))
            ranks.append(first_relevant_rank(scores[i], relevant_chunks(question, by_id, index)))
        results.append({"limit": limit, "ranks": ranks, "seen": seen})
    return results


# endregion


def main() -> None:
    documents, questions = load_documents(), load_questions()
    print(f"{len(documents)} documents, {len(questions)} answerable questions\n")
    header = f"{'strategy':<10} {'size':>4} {'overlap':>7} {'chunks':>6} {'cut':>5} {'R@1':>5} {'R@3':>5} {'MRR':>5} {'words@3':>7}"
    print(header)
    for strategy, size, overlap in [
        ("fixed", 20, 0),
        ("fixed", 20, 10),
        ("fixed", 60, 0),
        ("fixed", 60, 15),
        ("sentence", 60, 0),
        ("recursive", 60, 0),
        ("structure", 60, 0),
        ("structure", 120, 0),
        ("fixed", 320, 0),
    ]:
        r = evaluate(documents, questions, strategy, size, overlap)
        print(
            f"{strategy:<10} {size:>4} {overlap:>7} {r['n_chunks']:>6} {r['cut']:>5.2f} "
            f"{r['recall_at_1']:>5.2f} {r['recall_at_3']:>5.2f} {r['mrr']:>5.2f} "
            f"{r['context_words_at_3']:>7.0f}"
        )


if __name__ == "__main__":
    main()
