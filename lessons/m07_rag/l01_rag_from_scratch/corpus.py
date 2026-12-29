"""The corpus every lesson of this module searches: the Skerra Station handbook.

Skerra Station does not exist. The handbook was written for this course, so no language
model has seen it in training, and any correct answer about it has to come from retrieval.

    from lessons.m07_rag.l01_rag_from_scratch.corpus import load_documents, load_questions

``corpus/*.md`` are the 24 documents. ``corpus/questions.json`` holds 48 questions; each
answerable one names the document that answers it and quotes the exact sentence that does
(the ``evidence``), which is what lets later lessons score retrieval automatically.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

CORPUS_DIR = Path(__file__).parent / "corpus"


@dataclass(frozen=True)
class Document:
    id: str  # file name without extension, for example "04_power_system"
    title: str  # the text of the first "# " heading
    text: str  # the whole Markdown file


@dataclass(frozen=True)
class Question:
    id: str
    kind: str  # "keyword" | "paraphrase" | "plain" | "unanswerable"
    question: str
    answer: str | None  # reference answer; None when the handbook does not say
    doc: str | None  # id of the document that answers it
    evidence: str | None  # exact quote from that document


def load_documents() -> list[Document]:
    """All handbook pages, in file order."""
    documents = []
    for path in sorted(CORPUS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].removeprefix("# ").strip()
        documents.append(Document(path.stem, title, text))
    return documents


def load_questions() -> list[Question]:
    """The question set, answerable questions first."""
    raw = json.loads((CORPUS_DIR / "questions.json").read_text(encoding="utf-8"))
    return [Question(**item) for item in raw]
