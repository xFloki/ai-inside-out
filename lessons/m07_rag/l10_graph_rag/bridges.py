"""Why does the walk miss the second paragraph?

First, a comparison of the questions it wins and loses: does the second paragraph mention one of
the starting things, so that it is one link away from the start? Then two repairs that use the
known answer. In 8 of the 10 two-paragraph questions the graph loses, the first paragraph is found and the
second is not. For each of them this prints the rank of the second paragraph, which has to be 5 or
better:

* ``now``    the search as it is
* ``link``   after adding a thing linked to exactly the two paragraphs, a perfect bridge
* ``start``  the same, and the walk also starts on that thing (one share more, of 11)

    uv run python -m lessons.m07_rag.l10_graph_rag.bridges
"""

from __future__ import annotations

import numpy as np

from lessons.m07_rag.l10_graph_rag.corpus import Question
from lessons.m07_rag.l10_graph_rag.evaluate import DEPTH, Experiment, evidence_of
from lessons.m07_rag.l10_graph_rag.graph_rag import SEED_FACTS, walk


def rank(visits: np.ndarray, paragraph: int, n_chunks: int) -> int:
    return 1 + int((visits[:n_chunks] > visits[paragraph]).sum())


def second_ranks(experiment: Experiment, questions: list[Question]) -> dict[str, dict[str, int]]:
    graph, search = experiment.graph.graph, experiment.graph
    size, n_chunks = len(graph.links), graph.n_chunks
    rows = {}
    for question in questions:
        if question.kind != "two_hop":
            continue
        first, second = evidence_of(question, experiment)
        found = search.search(question.question)
        top = found.chunks[: DEPTH["two_hop"]]
        if first not in top or second in top:
            continue
        links = np.zeros((size + 1, size + 1))  # one node more: the perfect bridge
        links[:size, :size] = graph.links
        links[size, [first, second]] = links[[first, second], size] = 1.0
        start = np.append(found.start, 0.0)
        shares = 2 * SEED_FACTS  # each starting fact gives one share to each of its two things
        moved = np.append(found.start * shares, 1.0) / (shares + 1)
        rows[question.id] = {
            "now": rank(found.visits, second, n_chunks),
            "link": rank(walk(links, start), second, n_chunks),
            "start": rank(walk(links, moved), second, n_chunks),
        }
    return rows


def one_link_away(experiment: Experiment, questions: list[Question]) -> dict[str, bool]:
    """For each two-paragraph question: does its second paragraph mention a starting thing?"""
    links, search = experiment.graph.graph.links, experiment.graph
    return {
        q.id: bool(links[evidence_of(q, experiment)[1]] @ search.search(q.question).start > 0)
        for q in questions
        if q.kind == "two_hop"
    }


def main() -> None:
    from lessons.m07_rag.l10_graph_rag.corpus import load_questions
    from lessons.m07_rag.l10_graph_rag.embedder import cross_encoder_scores, embed
    from lessons.m07_rag.l10_graph_rag.evaluate import build_experiment
    from lessons.m07_rag.l10_graph_rag.recorded import RecordedLLM

    experiment = build_experiment(embed, cross_encoder_scores, RecordedLLM())
    print("one link away from the start:", one_link_away(experiment, load_questions()))
    for name, row in second_ranks(experiment, load_questions()).items():
        print(name, row)


if __name__ == "__main__":
    main()
