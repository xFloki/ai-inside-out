"""Read a paragraph, write down what it says as facts: thing, relation, thing.

This is the expensive half of GraphRAG. A language model reads every chunk once, before any
question is asked, and the graph is made of what it wrote.

    uv run python -m lessons.m07_rag.l10_graph_rag.extract        # the facts of one paragraph
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from lessons.common.llm import LLM, Message
from lessons.m07_rag.l10_graph_rag.corpus import Chunk

MAX_TOKENS = 700

# region: prompt
PROMPT = """Turn a paragraph of a handbook into facts for a knowledge graph.

Write one fact per line, as: thing | relation | thing
- A thing is a person, a role, a place, a boat, a machine, an event, a rule, a date or an amount.
- Use the full name of each thing, always written the same way. Never write "it", "she" or "they".
- Write every fact of the paragraph, including who does what, where things are, numbers and times.
- Write only facts that are in the paragraph.

Example
Paragraph: Library. Opening times. The reading room opens at 09:00 and is run by Ada Moss, the \
head librarian. She also keeps the key to the archive, which is in the cellar.
Facts:
reading room | opens at | 09:00
Ada Moss | runs | reading room
Ada Moss | is | head librarian
Ada Moss | keeps the key to | archive
archive | is in | cellar

Paragraph: {text}
Facts:"""
# endregion


@dataclass(frozen=True)
class Fact:
    subject: str
    relation: str
    object: str
    chunk: int  # which paragraph says so


# region: parse
def clean(name: str) -> str:
    """One spelling per thing: lowercase, no article in front, single spaces."""
    name = re.sub(r"\s+", " ", name.strip(" .*-`\"'").lower())
    return re.sub(r"^(the|a|an) ", "", name)


def parse_facts(reply: str, chunk: int) -> list[Fact]:
    """Keep the lines that have exactly three parts. A model also writes lines that do not."""
    facts = []
    for line in reply.splitlines():
        parts = [part.strip() for part in line.split("|")]
        if len(parts) == 3 and clean(parts[0]) and clean(parts[2]):
            facts.append(Fact(clean(parts[0]), parts[1], clean(parts[2]), chunk))
    return list(dict.fromkeys(facts))


# endregion


def extract(chunk: Chunk, number: int, llm: LLM) -> list[Fact]:
    messages = [Message.user(PROMPT.format(text=chunk.search_text))]
    return parse_facts(llm.chat(messages, max_tokens=MAX_TOKENS).text, number)
