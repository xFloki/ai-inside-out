"""From notes to an answer: the model writes, and plain code checks."""

from __future__ import annotations

import re
from dataclasses import dataclass

from lessons.common.llm import LLM
from lessons.m13_capstones.c02_research_agent.archive import Document, normalize

NOT_FOUND = "The archive does not say."


# region: report
def passage(document: Document, quote: str) -> str:
    """The paragraph around a quote. A single sentence often says "he" or "the second version"."""
    paragraphs = document.text.split("\n\n")
    around = [p for p in paragraphs if normalize(quote) in normalize(p)]
    return around[0] if around else quote  # a quote may span two paragraphs


WRITER = (
    "You answer a question using only the numbered notes you are given. Answer in one or two "
    "short sentences, and after each fact put the number of its note in square brackets, "
    "like [2]. If two notes disagree, trust an official document over a forum post. "
    f"If the notes do not answer the question, reply exactly: {NOT_FOUND}"
)


@dataclass
class Report:
    answer: str
    cited: list[int]  # the notes the answer points at

    @property
    def found(self) -> bool:
        return NOT_FOUND not in self.answer


def write_report(
    llm: LLM, question: str, notes: list[tuple[str, str]], documents: dict[str, Document]
) -> Report:
    """Answer from the notes alone. The writer never sees the archive or the search."""
    if not notes:
        return Report(NOT_FOUND, [])
    listing = "\n".join(
        f"[{n}] {documents[id].title} ({documents[id].kind}, {documents[id].date}): "
        f"{passage(documents[id], quote)}"
        for n, (id, quote) in enumerate(notes, start=1)
    )
    prompt = f"Notes:\n{listing}\n\nQuestion: {question}"
    answer = llm.complete(prompt, system=WRITER, max_tokens=120).strip()
    numbers = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}
    return Report(answer, sorted(n for n in numbers if 1 <= n <= len(notes)))


# endregion
