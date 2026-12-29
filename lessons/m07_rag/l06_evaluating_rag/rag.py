"""The system under test: a plain RAG pipeline, small enough to read in a minute.

Retrieve the ``k`` nearest chunks, paste them into a prompt, ask the model. With
``k = 0`` nothing is retrieved and the model answers from memory ("closed book"), which
shows what the metrics look like when the answer cannot come from the handbook.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from lessons.common.llm import LLM
from lessons.m07_rag.l06_evaluating_rag.corpus import Chunk
from lessons.m07_rag.l06_evaluating_rag.metrics import ABSTAIN

Embedder = Callable[[Sequence[str]], np.ndarray]

SYSTEM_RAG = (
    "You answer questions about Skerra Station using only the handbook excerpts you are given. "
    f"Answer in one short sentence. If the excerpts do not contain the answer, reply exactly: {ABSTAIN}"
)
# Closed book: no excerpts and no way out. The model has to answer from what it "knows".
SYSTEM_CLOSED_BOOK = (
    "You answer questions about Skerra Station, a marine research station on an island. "
    "Answer in one short sentence."
)


@dataclass(frozen=True)
class System:
    """One configuration to evaluate: which retriever, and how many chunks go into the prompt."""

    id: str
    retriever: str | None  # "dense", "lexical", or None for closed book
    k: int


class Retriever:
    def __init__(self, chunks: list[Chunk], embed: Embedder) -> None:
        self.chunks = chunks
        self.embed = embed
        self.vectors = embed([c.text for c in chunks])  # (n_chunks, dim), unit length

    def search(self, query: str, k: int) -> list[int]:
        """Ids of the ``k`` chunks most similar to ``query``, best first."""
        scores = self.vectors @ self.embed([query])[0]  # (n_chunks,)
        return [int(i) for i in np.argsort(-scores, kind="stable")[:k]]


def format_context(chunks: Sequence[Chunk]) -> str:
    return "\n".join(f"[{n}] {chunk.text}" for n, chunk in enumerate(chunks, start=1))


def answer(question: str, context: Sequence[Chunk], llm: LLM) -> str:
    """Ask the model, with the retrieved chunks in the prompt (or with none)."""
    if not context:
        return llm.complete(f"Question: {question}", system=SYSTEM_CLOSED_BOOK, max_tokens=60)
    prompt = f"Excerpts:\n{format_context(context)}\n\nQuestion: {question}"
    return llm.complete(prompt, system=SYSTEM_RAG, max_tokens=60)
