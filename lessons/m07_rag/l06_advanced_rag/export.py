"""Export the data that the "Advanced RAG" page shows.

    uv run python -m lessons.m07_rag.l06_advanced_rag.export

Writes ``patterns.json`` to web/public/data/m07_rag/l06_advanced_rag/: every chunk with
its context sentence, every question, and what each pattern searched with and found.
The language model's replies come from the recording (see ``recorded.py``); the
embeddings are computed here with MiniLM. Running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.common.llm import LLM
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l06_advanced_rag.advanced_rag import (
    PATTERNS,
    Embedder,
    K,
    build_experiment,
)
from lessons.m07_rag.l06_advanced_rag.corpus import hops_found, load_questions
from lessons.m07_rag.l06_advanced_rag.embedder import MODEL_NAME

LESSON = "m07_rag/l06_advanced_rag"
SEED = 0
KINDS = ("keyword", "paraphrase", "plain", "multihop")


def build(embed: Embedder | None = None, llm: LLM | None = None) -> dict:
    """Run every pattern on every answerable question. Separate from writing, so tests can call it."""
    if embed is None:
        from lessons.m07_rag.l06_advanced_rag.embedder import embed
    if llm is None:
        from lessons.m07_rag.l06_advanced_rag.recorded import RecordedLLM

        llm = RecordedLLM()
    experiment = build_experiment(embed, llm)
    questions = [q for q in load_questions() if q.hops]

    runs: dict[str, dict[str, dict]] = {pattern: {} for pattern in PATTERNS}
    for q in questions:
        for pattern in PATTERNS:
            retrieval = experiment.run(pattern, q.question)
            results = []
            for chunk_id, score in retrieval.results:
                found = hops_found(q, [experiment.chunks[chunk_id]])
                hop = found.index(True) if True in found else -1
                results.append({"chunk": chunk_id, "score": score, "hop": hop})
            found = hops_found(q, [experiment.chunks[i] for i, _ in retrieval.results])
            runs[pattern][q.id] = {
                "queries": retrieval.queries,
                # multi-hop only: how many of the results came from the first search
                "first": len(retrieval.steps[0]["results"]) if len(retrieval.steps) > 1 else None,
                "results": results,
                "found": found,
                "hit": all(found),
            }

    summary = {}
    for pattern in PATTERNS:
        summary[pattern] = {}
        for kind in (*KINDS, "all"):
            hits = [runs[pattern][q.id]["hit"] for q in questions if kind in (q.kind, "all")]
            summary[pattern][kind] = {"hits": sum(hits), "n": len(hits)}

    return {
        "llm": llm.model,
        "embedder": MODEL_NAME,
        "k": K,
        "patterns": list(PATTERNS),
        "kinds": list(KINDS),
        "chunks": [
            {"doc": c.doc, "title": c.title, "heading": c.heading, "text": c.text, "context": ctx}
            for c, ctx in zip(experiment.chunks, experiment.contexts)
        ],
        "questions": [
            {
                "id": q.id,
                "kind": q.kind,
                "question": q.question,
                "answer": q.answer,
                "hops": [{"doc": h.doc, "evidence": list(h.evidence)} for h in q.hops],
            }
            for q in questions
        ],
        "runs": runs,
        "summary": summary,
    }


def main(embed: Embedder | None = None, llm: LLM | None = None) -> None:
    seed_everything(SEED)
    path = write_json(LESSON, "patterns", build(embed, llm), seed=SEED, digits=4)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
