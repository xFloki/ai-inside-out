"""Steps 3 to 5 of the app: one turn of the conversation.

    user message  →  standalone question  →  retrieval  →  prompt with numbered sources
                  →  answer with citations  →  citation check

``ChatSession.ask`` returns a ``Turn`` that keeps every intermediate result, so the
command line can print the sources and the page can show what happened inside.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from lessons.common.llm import LLM, estimate_tokens
from lessons.m13_capstones.c01_chat_with_your_documents.ingest import Chunk
from lessons.m13_capstones.c01_chat_with_your_documents.retrieve import Hit, Retriever

NOT_FOUND = "I could not find that in your documents."

# region: rewrite
REWRITE_PROMPT = """Rewrite the user's last message as one complete \
question that makes sense without the conversation. Replace words such as \
"it", "that", "there" or "who is that" with the thing they refer to. If the \
last message is already complete, or changes the subject, copy it.

Example 1
User: When does the museum open?
Assistant: The museum opens at 9:00.
Last message: and on Sundays?
Complete question: When does the museum open on Sundays?

Example 2
User: Who runs the library?
Assistant: The head librarian runs it.
Last message: What is their phone number?
Complete question: What is the phone number of the head librarian?

Now the real one.
{history}
Last message: {message}
Complete question:"""


def standalone_question(message: str, history: list[tuple[str, str]], llm: LLM) -> str:
    """Make a follow-up such as "and in winter?" searchable on its own."""
    if not history:
        return message
    lines = "\n".join(f"User: {q}\nAssistant: {a}" for q, a in history[-3:])
    reply = llm.complete(REWRITE_PROMPT.format(history=lines, message=message), max_tokens=60)
    first_line = (reply.strip().splitlines() or [message])[0]
    return first_line.removeprefix("Complete question:").strip(' "') or message


# endregion

# region: prompt
SYSTEM = (
    "You answer questions using only the numbered sources you are given. "
    "Answer in one or two short sentences, and after each fact put the "
    "number of the source it comes from in square brackets, like [2]. If "
    f"the sources do not contain the answer, reply exactly: {NOT_FOUND}"
)


def build_prompt(question: str, sources: list[Chunk]) -> str:
    listing = "\n".join(
        f"[{n}] ({chunk.headings}) {chunk.text}" for n, chunk in enumerate(sources, start=1)
    )
    return f"Sources:\n{listing}\n\nQuestion: {question}"


def fit_budget(chunks: list[Chunk], max_tokens: int) -> list[Chunk]:
    """Keep the best chunks, in order, until the context budget is spent. Always keep one."""
    kept: list[Chunk] = []
    used = 0
    for chunk in chunks:
        cost = estimate_tokens(chunk.indexed_text)
        if kept and used + cost > max_tokens:
            break
        kept.append(chunk)
        used += cost
    return kept


# endregion


# region: citations
def cited_sources(answer: str, n_sources: int) -> list[int]:
    """The source numbers the answer cites, without repeats, ignoring numbers that do not exist."""
    numbers = [int(n) for n in re.findall(r"\[(\d+)\]", answer)]
    return sorted({n for n in numbers if 1 <= n <= n_sources})


def all_citations_exist(sentence: str, n_sources: int) -> bool:
    numbers = [int(n) for n in re.findall(r"\[(\d+)\]", sentence)]
    return bool(numbers) and all(1 <= n <= n_sources for n in numbers)


def uncited_sentences(answer: str, n_sources: int) -> list[str]:
    """Sentences with no citation, or with a citation to a source that does not exist."""
    if answer.strip() == NOT_FOUND:
        return []
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", answer.strip())
    # a citation written after the full stop belongs to the sentence before it
    merged: list[str] = []
    for sentence in sentences:
        if merged and re.fullmatch(r"(\[\d+\]\s*)+", sentence.strip()):
            merged[-1] += " " + sentence.strip()
        else:
            merged.append(sentence)
    return [s for s in merged if s and not all_citations_exist(s, n_sources)]


# endregion


@dataclass
class Turn:
    message: str  # what the user typed
    question: str  # the standalone question that was searched and answered
    hits: list[Hit]  # the fused ranking
    sources: list[Chunk]  # what went into the prompt, in order: source 1, 2, …
    prompt: str
    answer: str
    cited: list[int]  # source numbers the answer points at
    uncited: list[str]  # sentences with no citation, or with one that does not exist
    prompt_tokens: int


@dataclass
class ChatSession:
    retriever: Retriever
    llm: LLM
    k: int = 4
    max_context_tokens: int = 600
    history: list[tuple[str, str]] = field(default_factory=list)

    # region: ask
    def ask(self, message: str) -> Turn:
        question = standalone_question(message, self.history, self.llm)
        hits = self.retriever.search(question, self.k)
        chunks = [self.retriever.index.chunks[hit.chunk] for hit in hits]
        sources = fit_budget(chunks, self.max_context_tokens)
        prompt = build_prompt(question, sources)
        answer = self.llm.complete(prompt, system=SYSTEM, max_tokens=120).strip()
        self.history.append((message, answer))
        return Turn(
            message,
            question,
            hits,
            sources,
            prompt,
            answer,
            cited_sources(answer, len(sources)),
            uncited_sentences(answer, len(sources)),
            estimate_tokens(SYSTEM) + estimate_tokens(prompt),
        )

    # endregion
