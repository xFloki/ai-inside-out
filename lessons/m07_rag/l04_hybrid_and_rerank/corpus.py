"""The Skerra Station handbook, cut into paragraphs, and the questions asked about it.

The handbook lives in lesson 1 of this module, which exports it to
``web/public/data/m07_rag/l01_rag_from_scratch/corpus.json``. Lessons do not import each
other, so this file reads that export. It is read from the repository itself, not from
``AIO_DATA_DIR``, so a test that redirects its own exports still finds the corpus.

A passage here is one paragraph. The page title and the section heading above it travel with
it as context: "Power system. Fault codes. The dashboard shows a code when ...".
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from lessons.common.data import repo_root

CORPUS_FILE = (
    repo_root() / "web" / "public" / "data" / "m07_rag" / "l01_rag_from_scratch" / "corpus.json"
)


@dataclass(frozen=True)
class Passage:
    id: str  # "04_power_system#4": document id and paragraph number
    doc: str  # id of the handbook page
    title: str  # title of the page
    heading: str  # section heading above the paragraph ("" for the introduction)
    text: str  # the paragraph itself

    @property
    def search_text(self) -> str:
        """What the retrievers index: title, heading and paragraph in one string."""
        return ". ".join(part for part in (self.title, self.heading, self.text) if part)


@dataclass(frozen=True)
class Question:
    id: str
    kind: str  # "keyword" | "paraphrase" | "plain" | "unanswerable"
    question: str
    answer: str | None
    doc: str | None  # id of the page that answers it
    evidence: str | None  # exact quote from that page


def _load() -> dict:
    return json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]


# region: passages
def split_passages(doc_id: str, markdown: str) -> list[Passage]:
    """One passage per paragraph. Heading lines are not passages; they label what follows."""
    passages: list[Passage] = []
    title, heading = "", ""
    for block in markdown.split("\n\n"):
        block = block.strip()
        if block.startswith("# "):
            title = block.removeprefix("# ")
        elif block.startswith("## "):
            heading = block.removeprefix("## ")
        elif block:
            passages.append(Passage(f"{doc_id}#{len(passages)}", doc_id, title, heading, block))
    return passages


# endregion


def load_passages() -> list[Passage]:
    """Every paragraph of the handbook, in reading order."""
    return [p for d in _load()["documents"] for p in split_passages(d["id"], d["text"])]


def load_questions(*, answerable_only: bool = False) -> list[Question]:
    questions = [Question(**q) for q in _load()["questions"]]
    if answerable_only:
        questions = [q for q in questions if q.evidence is not None]
    return questions


def gold_passage(question: Question, passages: list[Passage]) -> int:
    """Index of the one passage that contains the question's evidence quote."""
    hits = [
        i for i, p in enumerate(passages) if p.doc == question.doc and question.evidence in p.text
    ]
    if len(hits) != 1:
        raise ValueError(f"{question.id}: expected one gold passage, found {len(hits)}")
    return hits[0]
