"""Write the data the page shows to ``web/public/data/m07_rag/l10_graph_rag/``.

    uv run python -m lessons.m07_rag.l10_graph_rag.export

* ``walks.json``: for every question, the part of the graph around its answer and where the
  walker is after 0, 1, 2, 3 and 50 steps.
* ``methods.json``: what each of the five methods returned for every question, and the totals.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l10_graph_rag.corpus import Question, load_questions
from lessons.m07_rag.l10_graph_rag.evaluate import (
    DEPTH,
    KINDS,
    METHODS,
    Experiment,
    build_experiment,
    compare,
    score,
)
from lessons.m07_rag.l10_graph_rag.graph_rag import GraphSearch, walk
from lessons.m07_rag.l10_graph_rag.names import compare_names, similar_pairs

LESSON_ID = "m07_rag/l10_graph_rag"
STEPS = (0, 1, 2, 3, 50)
SHOWN_CHUNKS = 6
SHOWN_THINGS = 9


def evidence_of(question: Question, experiment: Experiment) -> list[int]:
    """The paragraph that holds each fact the question needs."""
    return [
        next(i for i, chunk in enumerate(experiment.chunks) if any(q in chunk.text for q in quotes))
        for quotes in question.evidence
    ]


def picture(question: Question, search: GraphSearch, evidence: list[int]) -> dict[str, Any]:
    """The corner of the graph worth drawing: the best paragraphs and what connects them."""
    graph = search.graph
    result = search.search(question.question)
    chunks = result.chunks[:SHOWN_CHUNKS]
    if question.kind == "two_hop":  # show the missing paragraph too, so its place can be read
        chunks += [i for i in dict.fromkeys(evidence) if i not in chunks]

    # Things: where the walk starts, then those that join the most of the visits to these chunks.
    first = graph.n_chunks
    joined = graph.links[first:, chunks].sum(axis=1)  # (n_things,) how many shown chunks name it
    weight = result.visits[first:] * (joined > 0) * (1 + 10 * (joined > 1))
    starts = [
        i for i in np.argsort(-result.start[first:], kind="stable") if result.start[first + i]
    ]
    # A thing that joins two shown paragraphs is what the picture is about: those come first.
    joins = [int(i) for i in np.argsort(-weight, kind="stable") if joined[i] > 1 and weight[i] > 0]
    things = list(dict.fromkeys([int(i) for i in joins[:4]] + [int(i) for i in starts]))
    things = sorted(things[:SHOWN_THINGS], key=lambda i: -result.visits[first + i])

    nodes = [first + i for i in things] + chunks
    steps = [walk(graph.links, result.start, steps=n) for n in STEPS]
    place = {i: n + 1 for n, i in enumerate(result.chunks)}
    pairs = [(a, b) for n, a in enumerate(nodes) for b in nodes[n + 1 :] if graph.links[a, b]]
    return {
        "facts": [
            {
                "text": [graph.facts[i].subject, graph.facts[i].relation, graph.facts[i].object],
                "chunk": graph.facts[i].chunk,
            }
            for i in result.facts
        ],
        "things": [graph.things[i] for i in things],
        "mentions": [int(graph.links[first + i, :first].sum()) for i in things],
        "chunks": chunks,
        "places": [place.get(i) for i in chunks],
        "links": [[nodes.index(a), nodes.index(b)] for a, b in pairs],
        "visits": [[float(v[node]) for node in nodes] for v in steps],  # (step, node)
    }


def main() -> None:
    from lessons.m07_rag.l10_graph_rag.embedder import cross_encoder_scores, embed
    from lessons.m07_rag.l10_graph_rag.recorded import RecordedLLM

    seed_everything(0)
    questions = load_questions()
    llm = RecordedLLM()
    experiment = build_experiment(embed, cross_encoder_scores, llm)
    graph = experiment.graph.graph
    chunks = [
        {"title": c.title, "heading": c.heading, "text": c.text, "id": c.id}
        for c in experiment.chunks
    ]

    listed = []
    for q in questions:
        evidence = evidence_of(q, experiment)
        rankings = {m: experiment.run(m, q.question)[: DEPTH[q.kind]] for m in METHODS}
        listed.append(
            {
                "id": q.id,
                "kind": q.kind,
                "question": q.question,
                "answer": q.answer,
                "evidence": evidence,
                "quotes": [list(quotes) for quotes in q.evidence],
                "top": rankings,
                "score": {m: score(q, r, experiment.chunks) for m, r in rankings.items()},
            }
        )

    write_json(
        LESSON_ID,
        "walks",
        {
            "steps": list(STEPS),
            "walks": {
                q.id: picture(q, experiment.graph, evidence_of(q, experiment))
                for q in questions
                if q.kind != "one"
            },
        },
        seed=0,
    )
    mentions = graph.links[graph.n_chunks :, : graph.n_chunks].sum(axis=1)  # (n_things,)
    builds = [r for r in llm.replies.values() if r["prompt_end"].endswith("Facts:")]
    write_json(
        LESSON_ID,
        "methods",
        {
            "chunks": chunks,
            "questions": listed,
            "depth": DEPTH,
            "counts": {kind: sum(q.kind == kind for q in questions) for kind in KINDS},
            "totals": compare(experiment, questions),
            "names": compare_names(experiment, questions),
            "graph": {
                "facts": len(graph.facts),
                "things": len(graph.things),
                "once": int((mentions == 1).sum()),
                "similar": len(similar_pairs(experiment)),
            },
            "build": {
                "model": llm.model,
                "calls": len(builds),
                "input_tokens": sum(r["input_tokens"] for r in builds),
                "output_tokens": sum(r["output_tokens"] for r in builds),
                "minutes": round(sum(r["seconds"] for r in builds) / 60),
            },
        },
        seed=0,
    )


if __name__ == "__main__":
    main()
