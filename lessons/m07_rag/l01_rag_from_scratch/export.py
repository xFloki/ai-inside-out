"""Export the data that the "RAG from scratch" page shows.

    uv run python -m lessons.m07_rag.l01_rag_from_scratch.export

Writes to web/public/data/m07_rag/l01_rag_from_scratch/. Running it twice gives identical files.

corpus.json       the handbook and the question set (the other lessons of the module read it)
chunks.json       every chunk with its text, its place in its document and its place on the map
questions.json    one trace per preset question: scores, top k, prompt, recorded answers;
                  plus the hit rate of retrieval over all 46 answerable questions
embeddings.bin    the vectors themselves: ``chunks`` (n_chunks, 384), ``questions`` (12, 384)

The language model is not needed here: its answers were recorded once by ``record.py``.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

import numpy as np
from sklearn.manifold import TSNE

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l01_rag_from_scratch.corpus import load_documents, load_questions
from lessons.m07_rag.l01_rag_from_scratch.embedder import DIM, MODEL_NAME, embed
from lessons.m07_rag.l01_rag_from_scratch.evaluate import hit_rate, relevant_chunks
from lessons.m07_rag.l01_rag_from_scratch.rag import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    TOP_K,
    Embed,
    build_prompt,
    chunk_corpus,
    cosine_scores,
    top_k,
)
from lessons.m07_rag.l01_rag_from_scratch.record import RECORDING

LESSON = "m07_rag/l01_rag_from_scratch"
SEED = 0
HIT_RATE_AT = (1, 2, 3, 4, 5, 8, 10)
LAYOUT = "t-SNE (exact, cosine distance, perplexity 12, PCA start) fitted on chunks and questions together"


def build_corpus() -> dict:
    """The handbook and its questions. The other lessons of the module read this file."""
    return {
        "documents": [asdict(d) for d in load_documents()],
        "questions": [asdict(q) for q in load_questions()],
    }


def layout_2d(vectors: np.ndarray) -> np.ndarray:
    """Place high-dimensional vectors on a plane so that near neighbours stay near.

    Returns (n, 2) coordinates scaled into [-1, 1]. The map is for looking at: retrieval
    itself always uses the full vectors.
    """
    tsne = TSNE(metric="cosine", perplexity=12, init="pca", method="exact", random_state=SEED)
    xy = tsne.fit_transform(vectors.astype(np.float64))  # (n, 2)
    xy = xy - (xy.max(axis=0) + xy.min(axis=0)) / 2
    return xy / np.abs(xy).max()


def build(embed: Embed = embed) -> dict[str, Any]:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    seed_everything(SEED)
    documents, questions = load_documents(), load_questions()
    recording = json.loads(RECORDING.read_text(encoding="utf-8"))
    recorded = {answer["id"]: answer for answer in recording["answers"]}
    presets = [q for answer_id in recorded for q in questions if q.id == answer_id]

    chunks = chunk_corpus(documents)
    chunk_vectors = embed([chunk.text for chunk in chunks])  # (n_chunks, dim)
    all_question_vectors = embed([q.question for q in questions])  # (n_questions, dim)
    preset_vectors = embed([q.question for q in presets])  # (n_presets, dim)
    xy = layout_2d(np.vstack([chunk_vectors, preset_vectors]))  # chunks first, then questions

    traces = []
    for number, question in enumerate(presets):
        scores = cosine_scores(preset_vectors[number], chunk_vectors)  # (n_chunks,)
        ranking = [int(i) for i in top_k(scores, len(chunks))]
        top = ranking[:TOP_K]
        relevant = relevant_chunks(question, chunks)
        prompt = build_prompt(question.question, [chunks[i] for i in top])
        answer = recorded[question.id]
        traces.append(
            {
                "id": question.id,
                "kind": question.kind,
                "question": question.question,
                "reference": question.answer,
                "doc": question.doc,
                "evidence": question.evidence,
                "x": xy[len(chunks) + number, 0],
                "y": xy[len(chunks) + number, 1],
                "scores": scores,
                "top": top,
                "relevant": relevant,
                "gold_rank": min((ranking.index(i) + 1 for i in relevant), default=None),
                "hit": any(i in top for i in relevant),
                "prompt": prompt,
                "prompt_matches_recording": prompt == answer["rag_prompt"],
                "answer_rag": answer["rag"],
                "answer_closed_book": answer["closed_book"],
            }
        )

    answerable = [q for q in questions if q.evidence is not None]
    kinds = sorted({q.kind for q in answerable})

    def rate(kind: str | None, k: int) -> float:
        keep = [i for i, q in enumerate(questions) if kind is None or q.kind == kind]
        subset = [questions[i] for i in keep]
        return hit_rate(subset, chunks, chunk_vectors, all_question_vectors[keep], k)

    return {
        "chunks": {
            "settings": {"chunk_size": CHUNK_SIZE, "chunk_overlap": CHUNK_OVERLAP, "top_k": TOP_K},
            "embedder": {"model": MODEL_NAME, "dim": int(chunk_vectors.shape[1])},
            "layout": LAYOUT,
            "documents": [
                {"id": d.id, "title": d.title, "n_chunks": sum(c.doc == d.id for c in chunks)}
                for d in documents
            ],
            "chunks": [
                {**asdict(chunk), "x": xy[chunk.id, 0], "y": xy[chunk.id, 1]} for chunk in chunks
            ],
        },
        "questions": {
            "generator": {
                key: recording[key]
                for key in ("model", "recorded", "settings", "system", "closed_book_system")
            },
            "evaluation": {
                "n_answerable": len(answerable),
                "n_by_kind": {kind: sum(q.kind == kind for q in answerable) for kind in kinds},
                "k": list(HIT_RATE_AT),
                "hit_rate": [rate(None, k) for k in HIT_RATE_AT],
                "hit_rate_by_kind": {kind: [rate(kind, k) for k in HIT_RATE_AT] for kind in kinds},
            },
            "questions": traces,
        },
        "tensors": {"chunks": chunk_vectors, "questions": preset_vectors},
    }


def write(data: dict[str, Any]) -> None:
    write_json(LESSON, "corpus", build_corpus(), seed=SEED)
    write_json(LESSON, "chunks", data["chunks"], seed=SEED)
    write_json(LESSON, "questions", data["questions"], seed=SEED)
    write_tensors(LESSON, "embeddings", data["tensors"], seed=SEED)


def main() -> None:
    data = build()
    assert data["chunks"]["embedder"]["dim"] == DIM
    stale = [t["id"] for t in data["questions"]["questions"] if not t["prompt_matches_recording"]]
    if stale:
        raise SystemExit(
            f"The prompts of {stale} changed since the answers were recorded. Run "
            "`uv run python -m lessons.m07_rag.l01_rag_from_scratch.record` again."
        )
    write(data)
    evaluation = data["questions"]["evaluation"]
    print(f"{len(data['chunks']['chunks'])} chunks, {len(data['questions']['questions'])} traces")
    rates = {k: round(float(rate), 3) for k, rate in zip(evaluation["k"], evaluation["hit_rate"])}
    print("hit rate at k:", rates)


if __name__ == "__main__":
    main()
