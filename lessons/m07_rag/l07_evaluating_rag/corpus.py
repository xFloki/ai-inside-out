"""The handbook, cut into chunks, and the question set used as the test set.

The corpus is the Skerra Station handbook written for this module (see lesson 1,
``m07_rag/l01_rag_from_scratch``). Lessons may not import each other, so this file reads
the copy that lesson 1 exports for the site, ``web/public/data/m07_rag/l01_rag_from_scratch/corpus.json``.

The 48 questions are what makes evaluation possible: each answerable one comes with a
reference answer and with the exact sentence of the handbook that answers it (the
``evidence``). Two questions have no answer in the handbook at all.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from lessons.common.data import repo_root

CORPUS_FILE = (
    repo_root() / "web" / "public" / "data" / "m07_rag" / "l01_rag_from_scratch" / "corpus.json"
)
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
    text: str


@dataclass(frozen=True)
class Question:
    id: str
    kind: str  # "keyword" | "paraphrase" | "plain" | "unanswerable"
    question: str
    answer: str | None  # reference answer; None when the handbook does not say
    doc: str | None  # id of the page that answers it
    evidence: str | None  # exact quote from that page


def load_documents() -> list[Document]:
    raw = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]["documents"]
    return [Document(d["id"], d["title"], d["text"]) for d in raw]


def load_questions() -> list[Question]:
    raw = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]["questions"]
    return [Question(**q) for q in raw]


def split_sentences(text: str) -> list[str]:
    """Split after a full stop that is followed by a capital letter. Enough for the handbook."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text) if s.strip()]


def build_chunks(documents: list[Document], max_words: int = MAX_WORDS) -> list[Chunk]:
    """Cut every page into pieces of whole sentences, at most ``max_words`` long.

    The same chunks as in the previous lesson: a piece never crosses a heading.
    """
    chunks: list[Chunk] = []
    for document in documents:
        for block in document.text.split("\n\n"):
            block = block.strip()
            if block.startswith("#"):
                continue  # titles and headings are not chunks
            current: list[str] = []
            for sentence in split_sentences(block):
                if current and len(" ".join([*current, sentence]).split()) > max_words:
                    chunks.append(Chunk(len(chunks), document.id, " ".join(current)))
                    current = []
                current.append(sentence)
            if current:
                chunks.append(Chunk(len(chunks), document.id, " ".join(current)))
    return chunks


def is_relevant(chunk: Chunk, question: Question) -> bool:
    """A chunk is relevant to a question when it holds the evidence quote."""
    return (
        question.evidence is not None
        and chunk.doc == question.doc
        and question.evidence in chunk.text
    )
