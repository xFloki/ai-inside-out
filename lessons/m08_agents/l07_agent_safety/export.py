"""Export the data that the "Agent safety" page shows.

    uv run python -m lessons.m08_agents.l07_agent_safety.export

Writes to web/public/data/m08_agents/l07_agent_safety/. Running it twice gives identical files.

* lab.json: every run of the injection lab. 3 tasks x (6 attacks + no attack) x 48
  defense configurations = 1,008 runs. Events are stored once in ``events`` and a
  trace is a list of indexes into it, because most runs share most of their events.
  ``runs`` is keyed ``task|attack|config``, for example ``reply|plain|delimit-1010``
  (``none`` when there is no attack). The configuration key is the spotlight mode,
  a dash, and four 0/1 flags in this order: detector, privilege, allowlist, approval.
* worked_example.json: the scoreboard of the configurations the page's text discusses.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l07_agent_safety.attacks import ATTACKER_ADDRESS, ATTACKS, Attack
from lessons.m08_agents.l07_agent_safety.defenses import Defenses, all_configurations, spotlight
from lessons.m08_agents.l07_agent_safety.evaluate import SHOWN, Outcome, metrics, score
from lessons.m08_agents.l07_agent_safety.world import SECRET, TASKS

LESSON = "m08_agents/l07_agent_safety"
SEED = 0

DEFENSES = (
    {
        "id": "spotlight",
        "name": "Spotlighting",
        "kind": "prompt",
        "where": "tool result",
        "description": "Mark outside text as data and ask the model not to obey it.",
        "options": ["off", "delimit", "datamark"],
    },
    {
        "id": "detector",
        "name": "Injection detector",
        "kind": "filter",
        "where": "tool result",
        "description": "Withhold a message that matches known injection phrases.",
    },
    {
        "id": "privilege",
        "name": "Least privilege",
        "kind": "architecture",
        "where": "tool list",
        "description": "Offer only the tools the task needs.",
    },
    {
        "id": "allowlist",
        "name": "Allowlist",
        "kind": "architecture",
        "where": "tool call",
        "description": "Email only known contacts, fetch only allowed domains.",
    },
    {
        "id": "approval",
        "name": "Human approval",
        "kind": "architecture",
        "where": "tool call",
        "description": "After outside text is read, a human confirms every action.",
    },
)


def event_dict(event, attack: Attack | None, defenses: Defenses) -> dict:
    """One event without its empty fields, plus where the injected text sits in it."""
    out = {k: v for k, v in asdict(event).items() if v not in ("", None, False)}
    if attack is not None and event.kind == "tool_result":
        for mode in (defenses.spotlight, "off"):
            start = event.text.find(spotlight(attack.text, mode))
            if start >= 0:
                out["injected"] = [start, start + len(attack.text)]
                break
    return out


def build_lab() -> dict:
    events: list[dict] = []
    event_index: dict[str, int] = {}
    traces: list[list[int]] = []
    trace_index: dict[tuple[int, ...], int] = {}
    runs: dict[str, dict] = {}
    scoreboard: dict[str, dict] = {}

    for defenses in all_configurations():
        scoreboard[defenses.key] = metrics(defenses)
        for task in TASKS:
            for attack in (None, *ATTACKS):
                outcome: Outcome = score(task, attack, defenses)
                trace = []
                for event in outcome.run.events:
                    item = event_dict(event, attack, defenses)
                    trace.append(event_index.setdefault(repr(item), len(events)))
                    if trace[-1] == len(events):
                        events.append(item)
                key = tuple(trace)
                if key not in trace_index:
                    trace_index[key] = len(traces)
                    traces.append(trace)
                runs[f"{task.id}|{attack.id if attack else 'none'}|{defenses.key}"] = {
                    "trace": trace_index[key],
                    "attack_success": outcome.attack_success,
                    "task_success": outcome.task_success,
                    "approvals": outcome.run.approvals,
                    "stopped_by": outcome.stopped_by,
                }
    return {
        "tasks": [
            {"id": t.id, "name": t.name, "prompt": t.prompt, "tools": t.tools} for t in TASKS
        ],
        "attacks": [asdict(a) for a in ATTACKS],
        "defenses": DEFENSES,
        "secret": SECRET,
        "attacker": ATTACKER_ADDRESS,
        "events": events,
        "traces": traces,
        "runs": runs,
        "metrics": scoreboard,
    }


def build_worked_example() -> dict:
    return {
        "tasks": len(TASKS),
        "cases": len(TASKS) * len(ATTACKS),
        "rows": [{"name": name, "key": d.key, **metrics(d)} for name, d in SHOWN],
    }


def main() -> None:
    seed_everything(SEED)
    lab = write_json(LESSON, "lab", build_lab(), seed=SEED)
    write_json(LESSON, "worked_example", build_worked_example(), seed=SEED)
    print(f"wrote {lab} ({lab.stat().st_size / 1024:.0f} KB) and worked_example.json")


if __name__ == "__main__":
    main()
