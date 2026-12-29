"""Run every pattern on every input and print what each run cost.

    uv run python -m lessons.m08_agents.l04_patterns.demo

The default model is the scripted one from ``tasks.py``. To try the same wiring on a
real model, set ``AIO_LLM`` (``local``, ``openai`` or ``anthropic``); the replies, and
so the paths taken, then depend on that model.
"""

from __future__ import annotations

import os

from lessons.common.llm import get_llm
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l04_patterns.tasks import run_all
from lessons.m08_agents.l04_patterns.tracing import summarize


def main() -> None:
    seed_everything(0)
    scripted = os.environ.get("AIO_LLM", "scripted") == "scripted"
    runs = run_all(None if scripted else get_llm())
    print(f"{'pattern':<12} {'input':<10} {'calls':>5} {'tokens':>6} {'seconds':>7}  outcome")
    for run in runs:
        cost = summarize(run.events)
        print(
            f"{run.pattern:<12} {run.case:<10} {cost.calls:>5} {cost.tokens:>6} "
            f"{cost.seconds:>7.2f}  {run.outcome}"
        )
    print("\nseconds are simulated: 0.4 s per call plus 0.02 s per output token.")


if __name__ == "__main__":
    main()
