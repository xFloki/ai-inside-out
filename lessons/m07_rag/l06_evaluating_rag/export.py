"""Export the data that the "Evaluating RAG" page shows.

    uv run python -m lessons.m07_rag.l06_evaluating_rag.export

Writes ``eval.json`` to web/public/data/m07_rag/l06_evaluating_rag/: the test set, the
chunks, and for each system every question's ranking, answer and scores. The language
model's replies come from the recording (see ``recorded.py``); the embeddings are
computed here. Running it twice gives identical files.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.common.llm import LLM
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l06_evaluating_rag.corpus import build_chunks, load_documents, load_questions
from lessons.m07_rag.l06_evaluating_rag.embedder import MODEL_NAME
from lessons.m07_rag.l06_evaluating_rag.evaluating_rag import (
    K_MAX,
    SYSTEMS,
    Record,
    check_judge,
    diagnose,
    evaluate,
    judge_agreement,
    summarize,
)
from lessons.m07_rag.l06_evaluating_rag.metrics import mean, recall_at_k, reciprocal_rank
from lessons.m07_rag.l06_evaluating_rag.rag import Embedder

LESSON = "m07_rag/l06_evaluating_rag"
SEED = 0
LABELS = {
    "closed_book": "Closed book",
    "lexical_k3": "Word match, k = 3",
    "dense_k1": "MiniLM, k = 1",
    "dense_k3": "MiniLM, k = 3",
    "dense_k5": "MiniLM, k = 5",
}
WORKED_EXAMPLE = ("q41", "q16", "q13", "q17", "q30")  # five questions for the Intuition section


def recall_curve(records: list[Record], answerable: set[str]) -> dict:
    """recall@k for k = 1 … K_MAX, and MRR, for one retriever."""
    ranks = [r.rank for r in records if r.question in answerable]
    hits = [[rank == position for position in range(1, K_MAX + 1)] for rank in ranks]
    return {
        "recall": [mean([recall_at_k(h, k) for h in hits]) for k in range(1, K_MAX + 1)],
        "mrr": mean([reciprocal_rank(h) for h in hits]),
    }


def build(embedders: dict[str, Embedder] | None = None, llm: LLM | None = None) -> dict:
    """Evaluate every system. Separate from writing, so tests can call it."""
    if embedders is None:
        from lessons.m07_rag.l06_evaluating_rag.embedder import embed, toy_embed

        embedders = {"dense": embed, "lexical": toy_embed}
    if llm is None:
        from lessons.m07_rag.l06_evaluating_rag.recorded import RecordedLLM

        llm = RecordedLLM()

    questions = load_questions()
    answerable = {q.id for q in questions if q.answer is not None}
    results = evaluate(SYSTEMS, embedders, llm)
    by_id = {r.question: r for r in results["dense_k3"]}
    example_ranks = [by_id[qid].rank for qid in WORKED_EXAMPLE]
    example_hits = [[rank == p for p in range(1, K_MAX + 1)] for rank in example_ranks]

    return {
        "llm": llm.model,
        "embedder": MODEL_NAME,
        "k_max": K_MAX,
        "systems": [
            {"id": s.id, "label": LABELS[s.id], "retriever": s.retriever, "k": s.k} for s in SYSTEMS
        ],
        "questions": [asdict(q) for q in questions],
        "chunks": [{"doc": c.doc, "text": c.text} for c in build_chunks(load_documents())],
        "records": {
            s.id: [
                {**asdict(r), "diagnosis": diagnose(r, s.k, r.question in answerable)}
                for r in results[s.id]
            ]
            for s in SYSTEMS
        },
        "summary": {s.id: summarize(results[s.id], questions, s.k) for s in SYSTEMS},
        "curves": {
            "dense": recall_curve(results["dense_k3"], answerable),
            "lexical": recall_curve(results["lexical_k3"], answerable),
        },
        "agreement": judge_agreement(results, questions),
        "judge_check": check_judge(
            results["closed_book"],
            results["dense_k3"],
            3,
            build_chunks(load_documents()),
            llm,
        ),
        "worked_example": {
            "questions": list(WORKED_EXAMPLE),
            "ranks": example_ranks,
            "recall_at_3": mean([recall_at_k(h, 3) for h in example_hits]),
            "mrr": mean([reciprocal_rank(h) for h in example_hits]),
        },
    }


def main(embedders: dict[str, Embedder] | None = None, llm: LLM | None = None) -> None:
    seed_everything(SEED)
    path = write_json(LESSON, "eval", build(embedders, llm), seed=SEED, digits=4)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
