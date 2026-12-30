"""GraphRAG from scratch: an index of things and how they relate, and a walk over it.

Build, once: a language model turns every paragraph into facts (``extract.py``). Every thing it
names becomes a node, and so does every paragraph. A fact links its two things, and a paragraph
is linked to each thing it mentions.

Search, for every question: find the facts closest to the question, put a walker on their
things, let it wander along the links and jump back now and then, and rank the paragraphs by
how often it is there. The walk is personalized PageRank, as in HippoRAG.

    uv run python -m lessons.m07_rag.l10_graph_rag.graph_rag "How long is the boat with a defibrillator?"
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from lessons.m07_rag.l10_graph_rag.extract import Fact
from lessons.m07_rag.l10_graph_rag.hybrid import Embedder, ranked

SEED_FACTS = 5  # how many facts the walk starts from
JUMP_BACK = 0.5  # chance that a step returns to a starting thing instead of following a link


@dataclass
class Walk:
    """What one search did, kept whole because the lesson shows it."""

    facts: list[int]  # the facts closest to the question, best first
    start: np.ndarray  # (n_nodes,) where the walker starts, sums to 1
    visits: np.ndarray  # (n_nodes,) share of the time spent on each node, sums to 1
    chunks: list[int]  # paragraphs, most visited first


# region: build
class Graph:
    """Nodes are the paragraphs, numbered first, and then the things."""

    def __init__(self, facts: Sequence[Fact], n_chunks: int) -> None:
        self.facts = list(facts)
        self.n_chunks = n_chunks
        names = dict.fromkeys(name for f in self.facts for name in (f.subject, f.object))
        self.things = list(names)
        self.node = {name: n_chunks + i for i, name in enumerate(self.things)}

        size = n_chunks + len(self.things)
        self.links = np.zeros((size, size))  # (n_nodes, n_nodes), 1 where two nodes are linked
        for fact in self.facts:
            a, b = self.node[fact.subject], self.node[fact.object]
            for x, y in ((a, b), (a, fact.chunk), (b, fact.chunk)):
                if x != y:
                    self.links[x, y] = self.links[y, x] = 1.0


# endregion


# region: walk
def walk(
    links: np.ndarray, start: np.ndarray, jump_back: float = JUMP_BACK, steps: int = 50
) -> np.ndarray:
    """Personalized PageRank: the share of its time a walker spends on every node."""
    degree = links.sum(axis=0)
    move = links / np.maximum(degree, 1)  # column j: where the walker goes from node j
    move[:, degree == 0] = start[:, None]  # nowhere to go: start again
    visits = start
    for _ in range(steps):
        visits = jump_back * start + (1 - jump_back) * move @ visits
    return visits


# endregion


# region: search
class GraphSearch:
    def __init__(self, graph: Graph, embed: Embedder) -> None:
        self.graph = graph
        self.embed = embed
        self.fact_vectors = embed([f"{f.subject} {f.relation} {f.object}" for f in graph.facts])

    def start(self, query: str) -> tuple[list[int], np.ndarray]:
        """The facts closest to the question, and an equal share of the start for their things."""
        similarity = self.fact_vectors @ self.embed([query])[0]  # (n_facts,)
        nearest = ranked(similarity)[:SEED_FACTS]
        start = np.zeros(len(self.graph.links))
        for i in nearest:
            fact = self.graph.facts[i]
            start[self.graph.node[fact.subject]] += 1
            start[self.graph.node[fact.object]] += 1
        return nearest, start / start.sum()

    def search(self, query: str) -> Walk:
        nearest, start = self.start(query)
        visits = walk(self.graph.links, start)
        chunks = ranked(visits[: self.graph.n_chunks], positive_only=True)
        return Walk(nearest, start, visits, chunks)


# endregion


def main() -> None:
    from lessons.m07_rag.l10_graph_rag.corpus import load_chunks
    from lessons.m07_rag.l10_graph_rag.embedder import embed
    from lessons.m07_rag.l10_graph_rag.extract import extract
    from lessons.m07_rag.l10_graph_rag.recorded import RecordedLLM

    query = " ".join(sys.argv[1:]) or "How long is the boat that has a defibrillator on board?"
    chunks, llm = load_chunks(), RecordedLLM()
    facts = [fact for i, chunk in enumerate(chunks) for fact in extract(chunk, i, llm)]
    search = GraphSearch(Graph(facts, len(chunks)), embed)
    result = search.search(query)
    print(f"question: {query}\n\nclosest facts, where the walk starts:")
    for i in result.facts:
        print(f"  {facts[i].subject} | {facts[i].relation} | {facts[i].object}")
    print("\nparagraphs where the walker is most often:")
    for i in result.chunks[:5]:
        print(f"  {result.visits[i]:.4f}  [{chunks[i].id}] {chunks[i].text[:64]}...")


if __name__ == "__main__":
    main()
