"""Five ways to search the handbook, on the same 80 questions.

    uv run python -m lessons.m07_rag.l10_graph_rag.evaluate

* ``hybrid``   BM25 and embeddings, merged by rank
* ``rerank``   the same, and a cross-encoder reads the best 20 again
* ``loop``     hybrid search, a model reads 3 results and asks for a second search
* ``facts``    the facts closest to the question, and the paragraphs they came from: no links
* ``graph``    the walk over the graph

A ``one`` or ``two_hop`` question counts as found when the first 5 paragraphs hold all of its
evidence. A ``list`` question gets the share of its paragraphs that are in the first 10.
"""

from __future__ import annotations

from dataclasses import dataclass

from lessons.common.llm import LLM
from lessons.m07_rag.l10_graph_rag.corpus import Chunk, Question, load_chunks, load_questions
from lessons.m07_rag.l10_graph_rag.extract import extract
from lessons.m07_rag.l10_graph_rag.graph_rag import Graph, GraphSearch
from lessons.m07_rag.l10_graph_rag.hybrid import (
    Embedder,
    HybridSearch,
    PairScorer,
    ranked,
    rerank,
)
from lessons.m07_rag.l10_graph_rag.loop import search_twice

METHODS = ("hybrid", "rerank", "loop", "facts", "graph")
KINDS = ("one", "two_hop", "list")
DEPTH = {"one": 5, "two_hop": 5, "list": 10}


@dataclass
class Experiment:
    chunks: list[Chunk]
    hybrid: HybridSearch
    graph: GraphSearch
    score_pairs: PairScorer
    llm: LLM

    def run(self, method: str, question: str) -> list[int]:
        """Positions of the paragraphs this method returns, best first."""
        if method == "hybrid":
            return self.hybrid.search(question)
        if method == "rerank":
            first = self.hybrid.search(question)
            return rerank(question, first, self.hybrid.texts, self.score_pairs)
        if method == "loop":
            return search_twice(question, self.hybrid, self.llm)[0]
        if method == "facts":
            similarity = self.graph.fact_vectors @ self.graph.embed([question])[0]  # (n_facts,)
            return list(dict.fromkeys(self.graph.graph.facts[i].chunk for i in ranked(similarity)))
        if method == "graph":
            return self.graph.search(question).chunks
        raise ValueError(f"Unknown method {method!r}. Choose one of {METHODS}.")


def build_experiment(embed: Embedder, score_pairs: PairScorer, llm: LLM) -> Experiment:
    chunks = load_chunks()
    facts = [fact for i, chunk in enumerate(chunks) for fact in extract(chunk, i, llm)]
    hybrid = HybridSearch([chunk.search_text for chunk in chunks], embed)
    graph = GraphSearch(Graph(facts, len(chunks)), embed)
    return Experiment(chunks, hybrid, graph, score_pairs, llm)


def evidence_of(question: Question, experiment: Experiment) -> list[int]:
    """The paragraph that holds each fact the question needs."""
    return [
        next(i for i, chunk in enumerate(experiment.chunks) if any(q in chunk.text for q in quotes))
        for quotes in question.evidence
    ]


def score(question: Question, ranking: list[int], chunks: list[Chunk]) -> float:
    found = question.found([chunks[i] for i in ranking[: DEPTH[question.kind]]])
    return sum(found) / len(found) if question.kind == "list" else float(all(found))


def compare(experiment: Experiment, questions: list[Question]) -> dict[str, dict[str, float]]:
    """Method, then kind of question: the sum of the scores."""
    return {
        method: {
            kind: sum(
                score(q, experiment.run(method, q.question), experiment.chunks)
                for q in questions
                if q.kind == kind
            )
            for kind in KINDS
        }
        for method in METHODS
    }


def main() -> None:
    from lessons.m07_rag.l10_graph_rag.embedder import cross_encoder_scores, embed
    from lessons.m07_rag.l10_graph_rag.recorded import RecordedLLM

    questions = load_questions()
    experiment = build_experiment(embed, cross_encoder_scores, RecordedLLM())
    graph = experiment.graph.graph
    print(f"{graph.n_chunks} paragraphs, {len(graph.facts)} facts, {len(graph.things)} things\n")
    count = {kind: sum(q.kind == kind for q in questions) for kind in KINDS}
    print(f"{'':<8}{'one paragraph':>15}{'two paragraphs':>16}{'everything about X':>20}")
    for method, row in compare(experiment, questions).items():
        one, two = (f"{row[kind]:.0f} of {count[kind]}" for kind in ("one", "two_hop"))
        print(f"{method:<8}{one:>15}{two:>16}{row['list'] / count['list']:>20.0%}")


if __name__ == "__main__":
    main()
