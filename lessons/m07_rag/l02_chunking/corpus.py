"""Load the Skerra Station handbook, the corpus this module searches.

The handbook itself lives in lesson 1 of the module. Lessons never import each other, so
this lesson reads the copy that lesson 1 exported for the site:
``web/public/data/m07_rag/l01_rag_from_scratch/corpus.json`` (24 pages, 48 questions).
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from lessons.common.data import repo_root

CORPUS_FILE = (
    repo_root() / "web" / "public" / "data" / "m07_rag" / "l01_rag_from_scratch" / "corpus.json"
)


@dataclass(frozen=True)
class Document:
    id: str  # for example "04_power_system"
    title: str
    text: str  # the whole Markdown page


@dataclass(frozen=True)
class Question:
    id: str
    kind: str  # "keyword" | "paraphrase" | "plain" | "unanswerable"
    question: str
    answer: str | None
    doc: str | None  # id of the document that answers it
    evidence: str | None  # exact quote from that document; a chunk that contains it is relevant


def _load() -> dict:
    return json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]


def load_documents() -> list[Document]:
    return [Document(**item) for item in _load()["documents"]]


def load_questions(*, answerable_only: bool = True) -> list[Question]:
    """The question set. By default only the 46 questions the handbook can answer."""
    questions = [Question(**item) for item in _load()["questions"]]
    if answerable_only:
        questions = [q for q in questions if q.evidence is not None]
    return questions
