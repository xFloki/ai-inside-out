"""Does it matter for retrieval? Index the handbook as read in six ways and ask it 46 questions.

Every answerable question quotes the sentence that answers it (its evidence), so three things can
be counted with no human in the loop:

    intact   the quote is in the extracted text, word for word
    top 3    one of the 3 best chunks holds the whole quote
    page     one of the 3 best chunks comes from the right page, whatever state it is in

The first run downloads all-MiniLM-L6-v2:

    uv run python -m lessons.m07_rag.l02_text_from_files.evaluate
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from lessons.m07_rag.l02_text_from_files import embedder
from lessons.m07_rag.l02_text_from_files.corpus import Question, load_documents, load_questions
from lessons.m07_rag.l02_text_from_files.pdf import read_pdf
from lessons.m07_rag.l02_text_from_files.repair import (
    by_column,
    drop_furniture,
    find_compounds,
    join_lines,
    plain_letters,
    repair,
    to_lines,
)

SIZE, OVERLAP = 80, 20  # words per chunk and words shared with the next, as in lesson 1
Embed = Callable[[Sequence[str]], np.ndarray]


def readings() -> dict[str, list[str]]:
    """The 24 pages of running text, read in six ways. Each way adds one repair to the last."""
    pages = plain_letters(read_pdf())
    clean = drop_furniture(pages)
    compounds = find_compounds(clean)
    across = [[line.text for line in to_lines(page)] for page in pages]
    columns = [[line.text for line in by_column(page)] for page in pages]
    no_furniture = [[line.text for line in by_column(page)] for page in clean]
    joined = [[b.text for b in join_lines(by_column(page), compounds)] for page in clean]
    texts = {
        "across": ["\n".join(page) for page in across],
        "columns": ["\n".join(page) for page in columns],
        "furniture": ["\n".join(page) for page in no_furniture],
        "hyphens": ["\n\n".join(page) for page in joined],
        "headings": repair(read_pdf()),
        "original": [doc.text for doc in load_documents()],
    }
    return {name: pages[:24] for name, pages in texts.items()}


def flat(text: str) -> str:
    return " ".join(text.split())


def windows(text: str) -> list[str]:
    """Windows of SIZE words that share OVERLAP words."""
    words = text.split()
    last = max(len(words) - OVERLAP, 1)
    return [" ".join(words[i : i + SIZE]) for i in range(0, last, SIZE - OVERLAP)]


# region: score
def score(pages: list[str], questions: list[Question], ids: list[str], embed: Embed) -> dict:
    """Index ``pages`` and count, over all questions, what survives and what is found."""
    index = [(doc, chunk) for doc, page in zip(ids, pages) for chunk in windows(page)]
    vectors = embed([chunk for _, chunk in index])  # (n_chunks, dim)
    asked = embed([q.question for q in questions])  # (n_questions, dim)
    rows = []
    for q, similarity in zip(questions, asked @ vectors.T):
        top = [index[i] for i in np.argsort(-similarity, kind="stable")[:3]]
        rows.append(
            {
                "id": q.id,
                "intact": flat(q.evidence) in flat(pages[ids.index(q.doc)]),
                "top3": any(doc == q.doc and flat(q.evidence) in chunk for doc, chunk in top),
                "page": any(doc == q.doc for doc, _ in top),
            }
        )
    return {"chunks": len(index), "questions": rows}


# endregion


def evaluate(embed: Embed = embedder.embed) -> dict[str, dict]:
    ids = [doc.id for doc in load_documents()]
    questions = load_questions()
    return {name: score(pages, questions, ids, embed) for name, pages in readings().items()}


def count(result: dict, key: str) -> int:
    return sum(row[key] for row in result["questions"])


def main() -> None:
    results = evaluate()
    print(f"{'reading':<12}{'chunks':>8}{'intact':>8}{'top 3':>8}{'page':>8}   of 46 questions")
    for name, result in results.items():
        counts = "".join(f"{count(result, key):>8}" for key in ("intact", "top3", "page"))
        print(f"{name:<12}{result['chunks']:>8}{counts}")


if __name__ == "__main__":
    main()
