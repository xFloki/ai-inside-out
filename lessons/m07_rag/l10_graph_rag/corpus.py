"""The handbook, cut into paragraphs, and three kinds of questions about it.

The corpus is the Skerra Station handbook of lesson 1. Lessons do not import each other, so
this file reads the copy that lesson 1 exports for the site. A chunk is one paragraph, as in
the lesson on hybrid search.

The questions:

* 46 ``one`` questions of lesson 1, each answered by one paragraph;
* 24 ``two_hop`` questions, which need two paragraphs joined by something both mention
  (12 come from the lesson on advanced RAG, 12 are new);
* 10 ``list`` questions, which ask for everything the handbook says about one thing and need
  between 3 and 10 paragraphs.

``questions.json`` was written and committed before the graph existed, so no question was
chosen because one of the methods does well on it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from lessons.common.data import repo_root

CORPUS_FILE = (
    repo_root() / "web" / "public" / "data" / "m07_rag" / "l01_rag_from_scratch" / "corpus.json"
)
QUESTIONS_FILE = Path(__file__).parent / "questions.json"


@dataclass(frozen=True)
class Chunk:
    id: str  # "04_power_system#4": document id and paragraph number
    title: str  # title of the page
    heading: str  # section heading above the paragraph ("" for the introduction)
    text: str  # the paragraph itself

    @property
    def search_text(self) -> str:
        """What is indexed and what the model reads: title, heading and paragraph."""
        return ". ".join(part for part in (self.title, self.heading, self.text) if part)


@dataclass(frozen=True)
class Question:
    id: str
    kind: str  # "one" | "two_hop" | "list"
    question: str
    answer: str | None
    evidence: tuple[tuple[str, ...], ...]  # one entry per fact; any of its quotes will do
    bridge: str | None = None  # what joins the paragraphs, for two_hop and list
    new: bool = False  # written for this lesson

    def found(self, chunks: list[Chunk]) -> list[bool]:
        """For each fact the question needs: is it in one of these chunks?"""
        return [
            any(quote in chunk.text for chunk in chunks for quote in quotes)
            for quotes in self.evidence
        ]


def load_chunks() -> list[Chunk]:
    """Every paragraph of the handbook, in reading order."""
    chunks: list[Chunk] = []
    for document in json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]["documents"]:
        title, heading, number = "", "", 0
        for block in document["text"].split("\n\n"):
            block = block.strip()
            if block.startswith("# "):
                title = block.removeprefix("# ")
            elif block.startswith("## "):
                heading = block.removeprefix("## ")
            elif block:
                chunks.append(Chunk(f"{document['id']}#{number}", title, heading, block))
                number += 1
    return chunks


def load_questions() -> list[Question]:
    """The answerable questions of lesson 1, then the ones in ``questions.json``."""
    simple = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))["data"]["questions"]
    questions = [
        Question(q["id"], "one", q["question"], q["answer"], ((q["evidence"],),))
        for q in simple
        if q["evidence"]
    ]
    for q in json.loads(QUESTIONS_FILE.read_text(encoding="utf-8")):
        evidence = tuple(tuple(quotes) for quotes in q["evidence"])
        questions.append(
            Question(
                q["id"],
                q["kind"],
                q["question"],
                q["answer"],
                evidence,
                q["bridge"],
                q["set"] == "new",
            )
        )
    return questions
