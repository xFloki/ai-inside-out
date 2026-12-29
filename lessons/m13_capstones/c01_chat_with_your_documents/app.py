"""Chat with your documents: a local RAG app, end to end.

    uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.app --demo
    AIO_LLM=local uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.app --docs path/to/folder

``--demo`` replays a recorded conversation about the Skerra Station handbook, so it runs
with no language model. Without it you chat with the folder you name: the first run
builds the index (embedding every chunk), later runs load it from ``.cache/``.
Pick the model with ``AIO_LLM`` (``local``, ``openai`` for Ollama and other compatible
servers, ``anthropic``); see ``lessons/common/llm.py``.
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path

from lessons.common.data import cache_dir, repo_root
from lessons.common.llm import LLM, get_llm
from lessons.m13_capstones.c01_chat_with_your_documents.chat import ChatSession, Turn
from lessons.m13_capstones.c01_chat_with_your_documents.ingest import Embedder, open_index
from lessons.m13_capstones.c01_chat_with_your_documents.retrieve import Retriever

HANDBOOK = repo_root() / "lessons" / "m07_rag" / "l01_rag_from_scratch" / "corpus"
DEMO_CONVERSATION = (
    "When does the ferry leave Port Aldous?",
    "And in winter?",
    "How much luggage can I bring on it?",
    "What should I do when the dashboard shows E-520?",
    "What is the name of that person?",
    "What is the password of the Reef wireless network?",
)


def start_session(
    docs: Path, embed: Embedder, llm: LLM, index_dir: Path | None = None
) -> ChatSession:
    """Open (or build) the index of a folder and return a chat session over it."""
    if index_dir is None:
        name = hashlib.sha256(str(docs.resolve()).encode("utf-8")).hexdigest()[:12]
        index_dir = cache_dir() / "c01_chat" / "indexes" / name
    index, rebuilt = open_index(docs, index_dir, embed)
    files = len({c.source for c in index.chunks})
    print(
        f"{'Indexed' if rebuilt else 'Loaded'} {len(index.chunks)} chunks from {files} files in {docs}"
    )
    return ChatSession(Retriever(index, embed), llm)


def print_turn(turn: Turn) -> None:
    if turn.question != turn.message:
        print(f"  (searching for: {turn.question})")
    print(f"\n{turn.answer}\n")
    for n, chunk in enumerate(turn.sources, start=1):
        mark = "*" if n in turn.cited else " "
        print(f" {mark}[{n}] {chunk.source} · {chunk.headings}")
    if turn.uncited:
        print(f"  warning: {len(turn.uncited)} sentence(s) without a valid citation")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Chat with a folder of Markdown or text files.")
    parser.add_argument("--docs", type=Path, default=HANDBOOK, help="folder with .md or .txt files")
    parser.add_argument("--demo", action="store_true", help="replay the recorded conversation")
    args = parser.parse_args()

    from lessons.m13_capstones.c01_chat_with_your_documents.embedder import embed

    if args.demo:
        from lessons.m13_capstones.c01_chat_with_your_documents.recorded import RecordedLLM

        session = start_session(HANDBOOK, embed, RecordedLLM())
        for message in DEMO_CONVERSATION:
            print(f"> {message}")
            print_turn(session.ask(message))
        return

    session = start_session(args.docs, embed, get_llm(os.environ.get("AIO_LLM", "local")))
    print("Ask a question (empty line or Ctrl-D to quit).")
    while True:
        try:
            message = input("> ").strip()
        except EOFError:
            break
        if not message:
            break
        print_turn(session.ask(message))


if __name__ == "__main__":
    main()
