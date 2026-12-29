"""Export the data that the "Multi-agent systems" page shows.

    uv run python -m lessons.m08_agents.l05_multi_agent.export

Writes to web/public/data/m08_agents/l05_multi_agent/. Running it twice gives identical files.

* runs.json: the two tasks, each run three ways. Every run has its agents (the lead
  first), every event with simulated times and token counts, and a summary.
* a2a.json: an Agent Card and one SendMessage request with its response.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l05_multi_agent import a2a
from lessons.m08_agents.l05_multi_agent.agents import SECONDS_PER_CALL, SECONDS_PER_OUTPUT_TOKEN
from lessons.m08_agents.l05_multi_agent.tasks import CODE_TASK, MODES, QUESTION, READ_SECONDS, run

LESSON = "m08_agents/l05_multi_agent"
SEED = 0

TASKS = {
    "broad": {"title": "Broad: nine independent lookups", "prompt": QUESTION},
    "coupled": {"title": "Coupled: two functions that must agree", "prompt": CODE_TASK},
}


def build_runs() -> dict:
    runs = []
    for (task, mode), (_, label) in MODES.items():
        trace, answer, cost, ok, outcome = run(task, mode)
        events = [{k: v for k, v in asdict(e).items() if v is not None} for e in trace.events]
        runs.append(
            {
                "task": task,
                "mode": mode,
                "label": label,
                "agents": trace.agents(),
                "events": events,
                "answer": answer,
                "ok": ok,
                "outcome": outcome,
                "summary": asdict(cost),
            }
        )
    clock = {
        "seconds_per_call": SECONDS_PER_CALL,
        "seconds_per_output_token": SECONDS_PER_OUTPUT_TOKEN,
        "seconds_per_read": READ_SECONDS,
    }
    return {"tasks": TASKS, "clock": clock, "runs": runs}


def build_a2a() -> dict:
    request = a2a.request_for(
        "Objective: Find the license, download size and languages of Brisk-Embed."
    )
    return {"card": a2a.AGENT_CARD, "request": request, "response": a2a.send_message(request)}


def main() -> None:
    seed_everything(SEED)
    runs = write_json(LESSON, "runs", build_runs(), seed=SEED, digits=2)
    write_json(LESSON, "a2a", build_a2a(), seed=SEED)
    print(f"wrote {runs} ({runs.stat().st_size / 1024:.0f} KB) and a2a.json")


if __name__ == "__main__":
    main()
