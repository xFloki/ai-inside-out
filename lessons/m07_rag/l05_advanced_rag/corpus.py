"""The handbook, cut into chunks, and the questions this lesson asks about it.

The corpus is the Skerra Station handbook written for this module (see lesson 1,
``m07_rag/l01_rag_from_scratch``). Lessons may not import each other, so this file reads
the copy that lesson 1 exports for the site, ``web/public/data/m07_rag/l01_rag_from_scratch/corpus.json``.

Two question sets are used:

* the 48 questions of lesson 1, each answered by one sentence of one page, and
* ``multihop_questions.json`` in this folder: 12 questions that need two pages, because the
  first page names a role or a place and a second page says who or where that is.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from lessons.common.data import repo_root

CORPUS_FILE = (
    repo_root() / "web" / "public" / "data" / "m07_rag" / "l01_rag_from_scratch" / "corpus.json"
)
MULTIHOP_FILE = Path(__file__).parent / "multihop_questions.json"
MAX_WORDS = 40


@dataclass(frozen=True)
class Document:
    id: str  # for example "04_power_system"
    title: str
    text: str  # the whole Markdown page


@dataclass(frozen=True)
class Chunk:
    id: int  # position in the list of all chunks
    doc: str  # id of the page it was cut from
    title: str  # title of that page
    heading: str  # the "## " heading it sits under ("" for the introduction)
    text: str


@dataclass(frozen=True)
class Hop:
    """One piece of evidence a question needs: a page, and a quote that answers part of it."""

    doc: str
    evidence: tuple[str, ...]  # any one of these quotes counts


@dataclass(frozen=True)
class Question:
    id: str
    kind: str  # "keyword" | "paraphrase" | "plain" | "multihop" | "unanswerable"
    question: str
    answer: str | None
    hops: tuple[Hop, ...]  # one hop for a simple question, two for a multi-hop one


def load_documents() -> list[Document]:
    raw = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]["documents"]
    return [Document(d["id"], d["title"], d["text"]) for d in raw]


def load_questions() -> list[Question]:
    """Lesson 1's questions, then this lesson's multi-hop questions."""
    simple = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]["questions"]
    questions = [
        Question(
            q["id"],
            q["kind"],
            q["question"],
            q["answer"],
            (Hop(q["doc"], (q["evidence"],)),) if q["doc"] else (),
        )
        for q in simple
    ]
    for q in json.loads(MULTIHOP_FILE.read_text(encoding="utf-8")):
        hops = tuple(Hop(h["doc"], tuple(h["evidence"])) for h in q["hops"])
        questions.append(Question(q["id"], "multihop", q["question"], q["answer"], hops))
    return questions


def split_sentences(text: str) -> list[str]:
    """Split after a full stop that is followed by a capital letter. Enough for the handbook."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text) if s.strip()]


# region: chunking
def chunk_document(document: Document, max_words: int = MAX_WORDS) -> list[tuple[str, str]]:
    """Cut one page into (heading, text) pieces of whole sentences, at most ``max_words`` long.

    A piece never crosses a heading and never carries the heading in its text: it is
    exactly the kind of small chunk that reads fine in place and loses its subject when
    it is pulled out of the page.
    """
    pieces: list[tuple[str, str]] = []
    heading = ""
    for block in document.text.split("\n\n"):
        block = block.strip()
        if block.startswith("# "):
            continue  # the page title
        if block.startswith("## "):
            heading = block.removeprefix("## ").strip()
            continue
        current: list[str] = []
        for sentence in split_sentences(block):
            if current and len(" ".join([*current, sentence]).split()) > max_words:
                pieces.append((heading, " ".join(current)))
                current = []
            current.append(sentence)
        if current:
            pieces.append((heading, " ".join(current)))
    return pieces


# endregion


def build_chunks(documents: list[Document], max_words: int = MAX_WORDS) -> list[Chunk]:
    chunks: list[Chunk] = []
    for document in documents:
        for heading, text in chunk_document(document, max_words):
            chunks.append(Chunk(len(chunks), document.id, document.title, heading, text))
    return chunks


def hops_found(question: Question, chunks: list[Chunk]) -> list[bool]:
    """For each hop of the question: does one of these chunks contain its evidence?"""
    return [
        any(c.doc == hop.doc and any(quote in c.text for quote in hop.evidence) for c in chunks)
        for hop in question.hops
    ]
