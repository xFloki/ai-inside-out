"""Export the data that the "Chunking" page shows.

    uv run python -m lessons.m07_rag.l02_chunking.export

Writes three files to web/public/data/m07_rag/l02_chunking/ (schemas in the README):

    sweep.json       retrieval metrics for every strategy x size x overlap, and the rank of
                     every question's evidence in every configuration
    document.json    two handbook pages with their chunk boundaries in every configuration
    truncation.json  what happens when a page is longer than the embedding model can read

The first run scores about 23,500 chunks with all-MiniLM-L6-v2 (a few minutes on 4 CPU
cores); the vectors are cached under .cache/, so later runs take seconds. Running it twice
gives identical files.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l02_chunking import embedder
from lessons.m07_rag.l02_chunking.chunkers import CHUNKERS, WORDS, n_words, spans
from lessons.m07_rag.l02_chunking.corpus import load_documents, load_questions
from lessons.m07_rag.l02_chunking.evaluate import (
    mrr,
    overlap_words,
    recall_at_k,
    sweep,
    truncation_experiment,
)

LESSON = "m07_rag/l02_chunking"
SEED = 0

SIZES = (20, 30, 40, 60, 80, 120, 160, 240, 320)  # words; 320 is longer than any page
OVERLAPS = (0.0, 0.1, 0.25, 0.5)  # fraction of the size
SHOWCASE = ("04_power_system", "11_weather_and_storms")  # the pages the piece displays
LIMITS = (64, 128, 256, 512)  # tokens the embedding model is allowed to read
LABELS = {
    "fixed": "Fixed size",
    "sentence": "Sentences",
    "recursive": "Recursive",
    "structure": "Structure-aware",
}
METRICS = (
    "recall_at_1",
    "recall_at_3",
    "recall_at_5",
    "mrr",
    "cut",
    "n_chunks",
    "mean_words",
    "context_words_at_3",
    "redundancy",
    "over_limit",
)


@dataclass(frozen=True)
class Backend:
    """An embedding model and the two things we need to know about its tokenizer."""

    name: str
    embed: Callable[..., np.ndarray]  # embed(texts, max_tokens=256) -> (n, d) unit vectors
    count_tokens: Callable[[str], int]
    visible_chars: Callable[[str, int], int]  # characters covered by the first `limit` tokens


def real_backend() -> Backend:
    """all-MiniLM-L6-v2 and its WordPiece tokenizer."""
    from lessons.m07_rag.l02_chunking import with_libraries as lib

    tokenizer = lib.load_tokenizer()
    return Backend(
        name=embedder.MODEL_NAME,
        embed=embedder.embed,
        count_tokens=lambda text: lib.count_tokens(text, tokenizer),
        visible_chars=lambda text, limit: lib.visible_chars(text, tokenizer, limit),
    )


def toy_backend() -> Backend:
    """No model: bag-of-words vectors, and a "tokenizer" where one word is one token."""

    def first_words(text: str, limit: int) -> str:
        return " ".join(text.split()[: limit - 2])

    def visible(text: str, limit: int) -> int:
        words = spans(text, WORDS)
        return len(text) if len(words) <= limit - 2 else words[limit - 3][1]

    return Backend(
        name="toy bag-of-words",
        embed=lambda texts, max_tokens=256: embedder.toy_embed(
            [first_words(text, max_tokens) for text in texts]
        ),
        count_tokens=n_words,
        visible_chars=visible,
    )


def grid(results: dict, strategy: str, sizes: Sequence[int], overlaps: Sequence[float], pick):
    """Arrange one value per configuration as rows of sizes and columns of overlaps."""
    return [[pick(results[strategy, size, f]) for f in overlaps] for size in sizes]


def build(
    backend: Backend, sizes: Sequence[int] = SIZES, overlaps: Sequence[float] = OVERLAPS
) -> dict[str, dict]:
    """Compute the sweep and the showcase pages. Separate from writing, so tests can call it."""
    documents, questions = load_documents(), load_questions()
    results = sweep(documents, questions, sizes, overlaps, backend.embed, backend.count_tokens)
    doc_index = {doc.id: i for i, doc in enumerate(documents)}

    sweep_payload = {
        "embedder": backend.name,
        "strategies": [{"id": s, "label": LABELS[s]} for s in CHUNKERS],
        "sizes": list(sizes),
        "overlaps": list(overlaps),
        "n_documents": len(documents),
        "corpus_words": sum(n_words(doc.text) for doc in documents),
        "questions": [
            {"id": q.id, "kind": q.kind, "question": q.question, "doc": q.doc} for q in questions
        ],
        # metrics[strategy][metric][size index][overlap index]
        "metrics": {
            s: {m: grid(results, s, sizes, overlaps, lambda r, m=m: r[m]) for m in METRICS}
            for s in CHUNKERS
        },
        # ranks[strategy][size index][overlap index][question index]; 0 = the evidence was cut
        "ranks": {
            s: grid(results, s, sizes, overlaps, lambda r: [rank or 0 for rank in r["ranks"]])
            for s in CHUNKERS
        },
    }

    pages = []
    for doc_id in SHOWCASE:
        doc = documents[doc_index[doc_id]]
        chunked = {
            (s, size, f): CHUNKERS[s](doc.text, size, overlap_words(size, f))
            for s in CHUNKERS
            for size in sizes
            for f in overlaps
        }
        page_questions = []
        for i, q in enumerate(questions):
            if q.doc != doc_id:
                continue
            start = doc.text.index(q.evidence)
            page_questions.append(
                {
                    "id": q.id,
                    "question": q.question,
                    "answer": q.answer,
                    "evidence": [start, start + len(q.evidence)],
                    # rank[strategy][size][overlap], 0 = cut
                    "rank": {
                        s: grid(results, s, sizes, overlaps, lambda r, i=i: r["ranks"][i] or 0)
                        for s in CHUNKERS
                    },
                    # top1[strategy][size][overlap] = [document index, start, end] of the best hit
                    "top1": {
                        s: grid(
                            results,
                            s,
                            sizes,
                            overlaps,
                            lambda r, i=i: [
                                doc_index[r["top1"][i][0]],
                                r["top1"][i][1].start,
                                r["top1"][i][1].end,
                            ],
                        )
                        for s in CHUNKERS
                    },
                }
            )
        pages.append(
            {
                "id": doc.id,
                "title": doc.title,
                "text": doc.text,
                # chunks[strategy][size][overlap] = [start0, end0, start1, end1, …]
                "chunks": {
                    s: [
                        [
                            [x for c in chunked[s, size, f] for x in (c.start, c.end)]
                            for f in overlaps
                        ]
                        for size in sizes
                    ]
                    for s in CHUNKERS
                },
                # contexts[size][overlap] = heading path of every structure-aware chunk
                "contexts": [
                    [[c.context for c in chunked["structure", size, f]] for f in overlaps]
                    for size in sizes
                ],
                "questions": page_questions,
            }
        )
    document_payload = {
        "embedder": backend.name,
        "strategies": sweep_payload["strategies"],
        "sizes": list(sizes),
        "overlaps": list(overlaps),
        "titles": [doc.title for doc in documents],  # indexed by the document index in top1
        "pages": pages,
    }
    return {"sweep": sweep_payload, "document": document_payload}


def summarize(ranks: list[int | None]) -> dict:
    if not ranks:
        return {"n": 0, "recall_at_1": None, "recall_at_3": None, "mrr": None}
    return {
        "n": len(ranks),
        "recall_at_1": recall_at_k(ranks, 1),
        "recall_at_3": recall_at_k(ranks, 3),
        "mrr": mrr(ranks),
    }


def build_truncation(backend: Backend, limits: Sequence[int] = LIMITS) -> dict:
    """Whole pages as chunks, read by a model that stops after ``limit`` tokens."""
    documents, questions = load_documents(), load_questions()
    by_id = {doc.id: doc for doc in documents}
    runs = truncation_experiment(
        documents,
        questions,
        lambda texts, limit: backend.embed(texts, max_tokens=limit),
        backend.visible_chars,
        limits,
    )
    words = sum(n_words(doc.text) for doc in documents)
    tokens = sum(backend.count_tokens(doc.text) for doc in documents)
    results = []
    for run in runs:
        seen = [rank for rank, s in zip(run["ranks"], run["seen"]) if s]
        unseen = [rank for rank, s in zip(run["ranks"], run["seen"]) if not s]
        results.append(
            {
                "limit": run["limit"],
                **{k: v for k, v in summarize(run["ranks"]).items() if k != "n"},
                "seen": summarize(seen),  # questions whose evidence the model could read
                "unseen": summarize(unseen),  # questions whose evidence was beyond the limit
            }
        )
    return {
        "embedder": backend.name,
        "max_tokens": embedder.MAX_TOKENS,  # the limit the model ships with
        "tokens_per_word": tokens / words,
        "words_at_limit": (embedder.MAX_TOKENS - 2) * words / tokens,
        "limits": list(limits),
        "results": results,
        "pages": [
            {
                "id": doc.id,
                "title": doc.title,
                "words": n_words(doc.text),
                "tokens": backend.count_tokens(doc.text),
            }
            for doc in documents
        ],
        # evidence_token: how many tokens into its page the evidence ends
        "questions": [
            {
                "id": q.id,
                "doc": q.doc,
                "evidence_token": backend.count_tokens(
                    by_id[q.doc].text[: by_id[q.doc].text.index(q.evidence) + len(q.evidence)]
                ),
                "ranks": [run["ranks"][i] for run in runs],  # one per limit
            }
            for i, q in enumerate(questions)
        ],
    }


def main(
    backend: Backend | None = None,
    sizes: Sequence[int] = SIZES,
    overlaps: Sequence[float] = OVERLAPS,
) -> None:
    seed_everything(SEED)
    backend = backend or real_backend()
    payloads = build(backend, sizes, overlaps)
    payloads["truncation"] = build_truncation(backend)
    for name, payload in payloads.items():
        path = write_json(LESSON, name, payload, seed=SEED)
        print(f"wrote {path} ({path.stat().st_size / 1024:.0f} kB)")


if __name__ == "__main__":
    main()
