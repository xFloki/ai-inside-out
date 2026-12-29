"""RAG from scratch: chunk, embed, retrieve, generate.

Retrieval-augmented generation answers a question in two moves. First it *retrieves*: it
finds the few passages of a corpus that are closest in meaning to the question. Then it
*generates*: it hands those passages to a language model together with the question, and the
model answers from what it was just shown instead of from what it remembers.

This file is the whole pipeline, in the order it runs:

    documents --chunk--> chunks --embed--> vectors          (once, when the index is built)
    question  --embed--> vector --retrieve--> top k chunks --prompt--> LLM --> answer

Run the demo from the repository root:

    uv run python -m lessons.m07_rag.l01_rag_from_scratch.demo
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from lessons.common.llm import LLM, Message
from lessons.m07_rag.l01_rag_from_scratch.corpus import Document

#: An embedder turns n texts into an array of shape (n, dim) whose rows have length 1.
Embed = Callable[[Sequence[str]], np.ndarray]

CHUNK_SIZE = 80  # words per chunk
CHUNK_OVERLAP = 20  # words shared by neighbouring chunks
TOP_K = 4  # chunks handed to the model


# region: chunk
@dataclass(frozen=True)
class Chunk:
    id: int  # position in the index
    doc: str  # id of the document it was cut from
    title: str  # title of that document
    text: str  # exactly document.text[start:end]
    start: int  # character offsets inside the document
    end: int


def chunk_corpus(
    documents: Sequence[Document], size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[Chunk]:
    """Cut every document into windows of ``size`` words. Neighbours share ``overlap`` words."""
    chunks: list[Chunk] = []
    for document in documents:
        words = list(
            re.finditer(r"\S+", document.text)
        )  # each match knows where it starts and ends
        for first in range(0, len(words), size - overlap):
            window = words[first : first + size]
            start, end = window[0].start(), window[-1].end()
            text = document.text[start:end]
            chunks.append(Chunk(len(chunks), document.id, document.title, text, start, end))
            if first + size >= len(words):
                break  # this window already reached the end of the document
    return chunks


# endregion


# region: retrieve
def cosine_scores(query: np.ndarray, vectors: np.ndarray) -> np.ndarray:
    """Cosine similarity between one query and every chunk.

    Every vector has length 1, so the cosine of the angle is just the dot product, and all
    of them come out of a single matrix product.
    """
    return vectors @ query  # (n_chunks, dim) @ (dim,) -> (n_chunks,)


def top_k(scores: np.ndarray, k: int) -> np.ndarray:
    """Indices of the ``k`` highest scores, best first (ties keep their original order)."""
    return np.argsort(-scores, kind="stable")[:k]


# endregion


# region: prompt
SYSTEM = (
    "You answer questions about Skerra Station, a marine research station. "
    "Use only the handbook excerpts in the user's message. "
    "If they do not contain the answer, say that the handbook does not say."
)


def build_prompt(question: str, chunks: Sequence[Chunk]) -> str:
    """Put the retrieved chunks and the question into one message for the model."""
    excerpts = "\n\n".join(
        f"[{number}] {chunk.title}: {' '.join(chunk.text.split())}"
        for number, chunk in enumerate(chunks, start=1)
    )
    return (
        f"Handbook excerpts:\n\n{excerpts}\n\n"
        f"Question: {question}\n"
        "Answer in one or two sentences, using only the excerpts."
    )


# endregion


# region: answer
@dataclass(frozen=True)
class Answer:
    text: str  # what the model said
    prompt: str  # what it was shown
    chunks: list[Chunk]  # the retrieved chunks, best first
    scores: list[float]  # their cosine similarity to the question


class RAG:
    """An index over a corpus plus a language model that answers from what the index returns."""

    def __init__(self, documents: Sequence[Document], embed: Embed, llm: LLM, *, k: int = TOP_K):
        self.embed, self.llm, self.k = embed, llm, k
        self.chunks = chunk_corpus(documents)
        self.vectors = embed([chunk.text for chunk in self.chunks])  # (n_chunks, dim): the index

    def retrieve(self, question: str) -> tuple[list[Chunk], list[float]]:
        query = self.embed([question])[0]  # (dim,)
        scores = cosine_scores(query, self.vectors)  # (n_chunks,)
        best = top_k(scores, self.k)
        return [self.chunks[i] for i in best], [float(scores[i]) for i in best]

    def answer(self, question: str) -> Answer:
        chunks, scores = self.retrieve(question)
        prompt = build_prompt(question, chunks)
        reply = self.llm.chat([Message.system(SYSTEM), Message.user(prompt)], max_tokens=120)
        return Answer(reply.text.strip(), prompt, chunks, scores)


# endregion
