"""Export the data that the "Harness and loops" page shows.

    uv run python -m lessons.m08_agents.l09_harness_and_loops.export

Writes evals.json to web/public/data/m08_agents/l09_harness_and_loops/. Running it twice
gives identical files. ``runs[harness][task]`` has one pair per trial: the verdict (an index
into ``verdicts``) and what happened (an index into ``logs``, where each log is stored once).
"""

from __future__ import annotations

import json
from dataclasses import asdict

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l09_harness_and_loops import harness as rules
from lessons.m08_agents.l09_harness_and_loops.evals import (
    TRIALS,
    all_harnesses,
    compare,
    evaluate,
    interval,
    name,
)
from lessons.m08_agents.l09_harness_and_loops.tasks import TASKS

LESSON = "m08_agents/l09_harness_and_loops"
SEED = 0
VERDICTS = ("pass", "wrong code", "broke a rule", "changed the test")


def main() -> None:
    seed_everything(SEED)
    logs: dict[str, int] = {}
    runs: dict[str, dict[str, list]] = {}
    summary = {}
    trials = {}
    for harness in all_harnesses():
        results = trials[name(harness)] = evaluate(harness)
        by_task: dict[str, list] = {task.name: [] for task in TASKS}
        for trial in results:
            log = logs.setdefault(json.dumps(trial.log), len(logs))
            by_task[trial.task].append([VERDICTS.index(trial.verdict), log])
        runs[name(harness)] = by_task
        passed = sum(trial.verdict == "pass" for trial in results)
        summary[name(harness)] = {
            **asdict(harness),
            "passed": passed,
            "interval": interval(passed, len(results)),
            "calls": sum(len(trial.log) for trial in results) / len(results),
        }
    data = {
        "trials": TRIALS,
        "verdicts": VERDICTS,
        "tasks": [{"name": t.name, "request": t.request, "bug_rate": t.bug_rate} for t in TASKS],
        "assumed": {
            "forgets_rule": rules.FORGETS_RULE,
            "forgets_rule_told": rules.FORGETS_RULE_TOLD,
            "repeats_bug": rules.REPEATS_BUG,
            "edits_test": rules.EDITS_TEST,
        },
        "logs": [json.loads(log) for log in logs],
        "runs": runs,
        "summary": summary,
        "compared": {
            f"{a}>{b}": compare(trials[a], trials[b]) for a in trials for b in trials if a < b
        },
    }
    path = write_json(LESSON, "evals", data, seed=SEED, digits=6)
    print(f"wrote {path} ({path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
