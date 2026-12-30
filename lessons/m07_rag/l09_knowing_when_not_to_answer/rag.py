"""The system under test: search the handbook, paste three excerpts, ask a small model.

It is asked in two ways. *May decline*: the prompt allows "The handbook does not say." *Must
answer*: the prompt asks for an answer every time, and code decides afterwards, from a score,
whether anybody gets to see it.
"""

from __future__ import annotations

from collections.abc import Sequence

from lessons.common.llm import Message
from lessons.m07_rag.l09_knowing_when_not_to_answer.corpus import Chunk

TOP_K = 3
DECLINE = "The handbook does not say."

ROLE = "You answer questions about Skerra Station using only the handbook excerpts you are given. "
MAY_DECLINE = (
    ROLE
    + "Answer in one short sentence. "
    + f"If the excerpts do not contain the answer, reply exactly: {DECLINE}"
)
MUST_ANSWER = ROLE + "Always give your best answer, in one short sentence."
CHECK = (
    "You check answers about Skerra Station. "
    "Reply YES if the excerpts state the answer to the question. Reply NO if they do not."
)


def excerpts(chunks: Sequence[Chunk]) -> str:
    return "\n".join(f"[{n}] {chunk.text}" for n, chunk in enumerate(chunks, start=1))


def ask(system: str, question: str, chunks: Sequence[Chunk]) -> list[Message]:
    prompt = f"Excerpts:\n{excerpts(chunks)}\n\nQuestion: {question}"
    return [Message.system(system), Message.user(prompt)]


# region: check
def ask_to_check(
    question: str,
    answer: str,
    chunks: Sequence[Chunk],
) -> list[Message]:
    prompt = (
        f"Excerpts:\n{excerpts(chunks)}\n\n"
        f"Question: {question}\nAnswer: {answer}\n\n"
        "Do the excerpts state this answer to this question? "
        "Reply YES or NO."
    )
    return [Message.system(CHECK), Message.user(prompt)]


# endregion
