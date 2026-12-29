"""A research agent for the terminal: ask a question, watch it work, check its sources.

    uv run python -m lessons.m13_capstones.c02_research_agent.app --demo

    AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B \\
      uv run python -m lessons.m13_capstones.c02_research_agent.app \\
      --docs path/to/your/notes --question "Who decided to move the launch?"
"""

from __future__ import annotations

import argparse
import os
from collections.abc import Callable
from pathlib import Path

from lessons.common.llm import LLM, get_llm
from lessons.m13_capstones.c02_research_agent.agent import Research, Step, Toolbox, research
from lessons.m13_capstones.c02_research_agent.archive import ARCHIVE, load_archive
from lessons.m13_capstones.c02_research_agent.mcp import Client
from lessons.m13_capstones.c02_research_agent.report import Report, write_report

DEMO_QUESTION = "What pet does the programmer who fixed the Tide Warden bug have?"


# region: investigate
def investigate(
    llm: LLM,
    question: str,
    folder: Path = ARCHIVE,
    *,
    forgiving: bool = True,
    guard: bool = True,
    on_step: Callable[[Step], None] = lambda step: None,
) -> tuple[Research, Report]:
    """Start both servers, let the agent collect notes, and write the answer from the notes."""
    documents = load_archive(folder)
    flags = [str(folder)] + ([] if forgiving else ["--plain"])
    servers = [Client("archive_server", *flags), Client("notebook_server", *flags)]

    def enough(run: Research) -> bool:
        return write_report(llm, question, run.notes, documents).found

    try:
        run = research(llm, Toolbox(servers), question, enough, guard=guard, on_step=on_step)
    finally:
        for server in servers:
            server.close()
    return run, write_report(llm, question, run.notes, documents)


# endregion


def print_step(step: Step) -> None:
    arguments = ", ".join(str(value) for value in step.arguments.values())
    mark = {"ok": " ", "error": "!", "repeat": "="}[step.status]
    print(f"{step.turn:>3} {mark} {step.tool}({arguments})", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Research a question in a folder of documents.")
    parser.add_argument("--docs", type=Path, default=ARCHIVE, help="folder with .md files")
    parser.add_argument("--question", help="what to find out")
    parser.add_argument("--demo", action="store_true", help="replay a recorded run")
    args = parser.parse_args()
    if not args.demo and not args.question:
        parser.error("give a --question, or use --demo")

    if args.demo:
        from lessons.m13_capstones.c02_research_agent.recorded import RecordedLLM

        llm, folder, question = RecordedLLM(), ARCHIVE, DEMO_QUESTION
    else:
        llm = get_llm(os.environ.get("AIO_LLM", "local"))
        folder, question = args.docs.resolve(), args.question

    print(f"> {question}")
    run, report = investigate(llm, question, folder, on_step=print_step)
    print(f"\n{report.answer}\n")
    for number, (document, quote) in enumerate(run.notes, start=1):
        mark = "*" if number in report.cited else " "
        print(f' {mark}[{number}] {document}: "{quote}"')


if __name__ == "__main__":
    main()
