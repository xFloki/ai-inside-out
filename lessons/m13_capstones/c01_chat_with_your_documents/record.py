"""Record the real model's replies for the demo conversation.

    AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.record

Takes about a minute on 4 CPU cores, no GPU. ``export.py`` and ``app.py --demo`` then
replay the recording.
"""

from __future__ import annotations

from lessons.common.llm import get_llm
from lessons.common.seeds import seed_everything
from lessons.m13_capstones.c01_chat_with_your_documents.app import (
    DEMO_CONVERSATION,
    HANDBOOK,
    print_turn,
    start_session,
)
from lessons.m13_capstones.c01_chat_with_your_documents.embedder import embed
from lessons.m13_capstones.c01_chat_with_your_documents.recorded import RecordedLLM


def main() -> None:
    seed_everything(0)
    llm = RecordedLLM(live=get_llm())
    session = start_session(HANDBOOK, embed, llm)
    for message in DEMO_CONVERSATION:
        print(f"> {message}")
        print_turn(session.ask(message))
    llm.write()
    print(f"{len(llm.replies)} replies in {llm.path}")


if __name__ == "__main__":
    main()
