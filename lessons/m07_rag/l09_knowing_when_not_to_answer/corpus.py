"""The handbook in chunks, and 120 questions: 80 that it answers and 40 that it does not.

The handbook and 48 of the questions come from lesson 1, read from the copy it exports for the
site (lessons do not import each other). The other 72 are in ``questions.json``. They were written
before any model answered them. The 40 without an answer ask for things that this handbook could
well say and does not: a price, a name, a fault code that is not in the list.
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
    question: str
    answer: str | None  # reference answer; None when the handbook does not say
    doc: str | None  # id of the page that answers it
    evidence: str | None  # exact quote from that page


def load_documents() -> list[Document]:
    raw = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]["documents"]
    return [Document(d["id"], d["title"], d["text"]) for d in raw]


def load_questions() -> list[Question]:
    first = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]["questions"]
    more = json.loads((Path(__file__).parent / "questions.json").read_text(encoding="utf-8"))
    fields = ("id", "question", "answer", "doc", "evidence")
    return [Question(*(q[f] for f in fields)) for q in [*first, *more]]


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
