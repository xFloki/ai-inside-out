"""Record the real model's replies for every system and question (about an hour on 4 CPU cores).

    AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B \
      uv run python -m lessons.m13_capstones.c02_research_agent.record [system id ...]

Conversations that are already in the recording are not asked again.
"""

from __future__ import annotations

import sys

from lessons.common.llm import get_llm
from lessons.common.seeds import seed_everything
from lessons.m13_capstones.c02_research_agent.evaluate import (
    SYSTEMS,
    Result,
    evaluate,
    load_questions,
)
from lessons.m13_capstones.c02_research_agent.recorded import RecordedLLM


def main(only: list[str]) -> None:
    seed_everything(0)
    llm = RecordedLLM(live=get_llm())

    def progress(result: Result) -> None:
        mark = "ok " if result.correct else "BAD"
        run = result.run
        print(f"  {mark} {result.question.id:<15} {run.turns:>2} turns, {run.outcome:<10} ", end="")
        print(result.report.answer.replace("\n", " ")[:150], flush=True)
        llm.write()

    for system in SYSTEMS:
        if not only or system.id in only:
            print(system.label, flush=True)
            results = evaluate(system, llm, load_questions(), progress)
            print(f"  → {sum(r.correct for r in results)} of {len(results)} correct", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
