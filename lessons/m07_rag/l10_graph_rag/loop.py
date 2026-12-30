"""The other way to join two paragraphs: search, read, search again.

The multi-hop loop of the lesson "Advanced RAG", on top of hybrid search. It needs no graph and
one model call per question, where the graph needs one model call per paragraph, made once.
"""

from __future__ import annotations

from collections.abc import Sequence

from lessons.common.llm import LLM, Message
from lessons.m07_rag.l10_graph_rag.hybrid import HybridSearch

KEEP = 3  # how many paragraphs of the first search the model reads and we keep

PROMPT = """You help a search system answer questions from a handbook. You see a question and the \
notes found so far. Write one short search query for the fact that is still missing, using words \
from the notes. If the notes already hold the complete answer, write DONE.

Question: What is the phone number of the person who approves holidays?
Notes:
- Holidays are approved by the office manager.
- The office closes at 17:00.
Next search: office manager phone number

Question: {question}
Notes:
{notes}
Next search:"""


def follow_up(question: str, notes: Sequence[str], llm: LLM) -> str:
    """The second query the model asks for, or "" when it says it has enough."""
    prompt = PROMPT.format(question=question, notes="\n".join(f"- {note}" for note in notes))
    reply = llm.chat([Message.user(prompt)], max_tokens=40).text.strip()
    line = reply.splitlines()[0].removeprefix("Next search:").strip(' "`') if reply else ""
    return "" if line.upper().startswith("DONE") else line


def search_twice(question: str, hybrid: HybridSearch, llm: LLM) -> tuple[list[int], str]:
    """The best 3 of the first search, then what the second one adds, then the rest."""
    first = hybrid.search(question)
    query = follow_up(question, [hybrid.texts[i] for i in first[:KEEP]], llm)
    if not query:
        return first, query
    return list(dict.fromkeys(first[:KEEP] + hybrid.search(query) + first)), query
