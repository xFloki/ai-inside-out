"""A control for the recorded answers: what does the permission to say "I don't know" do by itself?

With excerpts, the system prompt also tells the model to say when the handbook does not say. The
closed-book prompt has no such line, so the two differ in more than the excerpts. Here the
closed-book question is asked again with that line added, and still without any excerpt.

    uv run python -m lessons.m07_rag.l01_rag_from_scratch.permission
"""

from __future__ import annotations

import json

from lessons.common.llm import Message, get_llm
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l01_rag_from_scratch.record import CLOSED_BOOK_SYSTEM, MAX_TOKENS, RECORDING

PERMISSION = " If you do not know the answer, say that the handbook does not say."


def main() -> None:
    seed_everything(0)
    recording = json.loads(RECORDING.read_text("utf-8"))
    llm = get_llm("local", model=recording["model"])
    for answer in recording["answers"]:
        reply = llm.chat(
            [Message.system(CLOSED_BOOK_SYSTEM + PERMISSION), Message.user(answer["question"])],
            max_tokens=MAX_TOKENS,
        )
        print(f"{answer['id']} {answer['question']}\n   {reply.text.strip()}")


if __name__ == "__main__":
    main()
