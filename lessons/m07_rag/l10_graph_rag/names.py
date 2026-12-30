"""One thing, several names: does joining them help?

The model wrote four names for one ship: ferry, petrel, mv petrel and friday ferry. Three repairs,
each scored like the graph in ``evaluate.py``:

* ``nodes``    join the four nodes and leave the facts as they were embedded
* ``facts``    write "ferry" in the facts before they are embedded, which joins the nodes too
* ``similar``  link every two things whose names are close as vectors, with no list by hand

    uv run python -m lessons.m07_rag.l10_graph_rag.names
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from lessons.m07_rag.l10_graph_rag.corpus import Question
from lessons.m07_rag.l10_graph_rag.evaluate import KINDS, Experiment, score
from lessons.m07_rag.l10_graph_rag.graph_rag import Graph, GraphSearch

SAME = {"petrel": "ferry", "mv petrel": "ferry", "friday ferry": "ferry"}
CLOSE = 0.8  # cosine similarity above which two names count as similar


def renamed(experiment: Experiment) -> Graph:
    graph = experiment.graph.graph
    facts = [
        replace(f, subject=SAME.get(f.subject, f.subject), object=SAME.get(f.object, f.object))
        for f in graph.facts
    ]
    return Graph(facts, graph.n_chunks)


def similar_pairs(experiment: Experiment) -> np.ndarray:
    """Positions of the things whose names are close. Shape (n_pairs, 2)."""
    vectors = experiment.graph.embed(experiment.graph.graph.things)  # (n_things, dim)
    return np.argwhere(np.triu(vectors @ vectors.T >= CLOSE, 1))


def repairs(experiment: Experiment) -> dict[str, GraphSearch]:
    embed = experiment.graph.embed
    facts = GraphSearch(renamed(experiment), embed)
    nodes = GraphSearch(renamed(experiment), embed)
    nodes.fact_vectors = experiment.graph.fact_vectors  # compared with the question as before

    original = experiment.graph.graph
    linked = Graph(original.facts, original.n_chunks)
    for a, b in similar_pairs(experiment) + original.n_chunks:
        linked.links[a, b] = linked.links[b, a] = 1.0
    return {
        "as it is": experiment.graph,
        "nodes": nodes,
        "facts": facts,
        "similar": GraphSearch(linked, embed),
    }


def compare_names(experiment: Experiment, questions: list[Question]) -> dict[str, dict[str, float]]:
    return {
        name: {
            kind: sum(
                score(q, search.search(q.question).chunks, experiment.chunks)
                for q in questions
                if q.kind == kind
            )
            for kind in KINDS
        }
        for name, search in repairs(experiment).items()
    }


def main() -> None:
    from lessons.m07_rag.l10_graph_rag.corpus import load_questions
    from lessons.m07_rag.l10_graph_rag.embedder import cross_encoder_scores, embed
    from lessons.m07_rag.l10_graph_rag.evaluate import build_experiment
    from lessons.m07_rag.l10_graph_rag.recorded import RecordedLLM

    experiment = build_experiment(embed, cross_encoder_scores, RecordedLLM())
    print(f"{len(similar_pairs(experiment))} pairs of similar names")
    for name, row in compare_names(experiment, load_questions()).items():
        print(
            f"{name:<10}{row['one']:>4.0f} of 46{row['two_hop']:>4.0f} of 24{row['list']:>7.1f} of 10"
        )


if __name__ == "__main__":
    main()
