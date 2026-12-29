"""Export the data that "The agent loop" page shows.

    uv run python -m lessons.m08_agents.l01_agent_loop.export

Writes to web/public/data/m08_agents/l01_agent_loop/. Running it twice gives identical files.

The runs come from ``recordings.json``, recorded once from a real model by ``record.py``.
This script does not call a model. It replays every recorded step through the code in
``agent_loop.py`` (same parse, same observation), then writes the runs for the trace player.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l01_agent_loop.agent_loop import (
    FILES,
    SHOP_TOOLS,
    act,
    parse_step,
    system_prompt,
)

LESSON = "m08_agents/l01_agent_loop"
SEED = 0
RECORDINGS = Path(__file__).with_name("recordings.json")

#: For each recorded run: a short title, whether the answer is right (judged by a person
#: against the files; the right answers are computed in the tests), and what to notice.
NOTES: dict[str, tuple[str, str, str]] = {
    "bells": (
        "Count the bells",
        "correct",
        "A clean run: find the files, read both months, add with the tool, answer.",
    ),
    "helmet_price": (
        "Price of a helmet",
        "correct",
        "Right answer, one wasted step: it asks the calculator what 45 is.",
    ),
    "march_revenue": (
        "March revenue",
        "wrong",
        "Every step looks sensible, and the answer is wrong. In step 4 the last helmet is "
        "priced as a pump (19 instead of 45). Nothing in the loop checks the sum.",
    ),
    "may_helmets": (
        "Two helmets in May",
        "wrong",
        "It answers a different question: it counts every April order as a helmet and never "
        "reads the note that says helmets cost 49 from May.",
    ),
    "phone": (
        "A question with no answer",
        "gave_up",
        "The number is not in any file. The agent repeats itself, then searches, then breaks "
        "the format on its last turn. The step limit is what ends the run.",
    ),
}


def load_recording() -> dict[str, Any]:
    return json.loads(RECORDINGS.read_text())


def check_recording(recording: dict[str, Any]) -> None:
    """Fail loudly if a recorded step no longer replays the same way through today's code."""
    tools = {tool.name: tool for tool in SHOP_TOOLS}
    for run in recording["runs"]:
        for number, recorded in enumerate(run["steps"], start=1):
            where = f"{run['id']} step {number}"
            try:
                step = parse_step(recorded["raw"])
            except ValueError:
                if recorded["action"] is not None or recorded["final_answer"] is not None:
                    raise ValueError(f"{where}: the raw reply no longer parses") from None
                continue
            parsed = (step.thought, step.action, step.action_input, step.final_answer)
            kept = (
                recorded["thought"],
                recorded["action"],
                recorded["action_input"],
                recorded["final_answer"],
            )
            if parsed != kept:
                raise ValueError(f"{where}: the raw reply parses differently now")
            if step.action is not None and act(step, tools) != recorded["observation"]:
                raise ValueError(f"{where}: the tool returns something else now")


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    seed_everything(SEED)
    recording = load_recording()
    check_recording(recording)
    runs = []
    for run in recording["runs"]:
        title, verdict, note = NOTES[run["id"]]
        runs.append(
            {
                "id": run["id"],
                "title": title,
                "task": run["task"],
                "expected": run["expected"],
                "answer": run["answer"],
                "outcome": run["outcome"],
                "verdict": verdict,
                "note": note,
                "seconds": run["seconds"],
                "steps": [
                    {
                        "thought": step["thought"],
                        "action": step["action"],
                        "actionInput": step["action_input"],
                        "observation": step["observation"],
                        "finalAnswer": step["final_answer"],
                        "raw": step["raw"],
                        "inputTokens": step["input_tokens"],
                        "outputTokens": step["output_tokens"],
                    }
                    for step in run["steps"]
                ],
            }
        )
    return {
        "model": recording["model"],
        "hardware": recording["hardware"],
        "decoding": recording["decoding"],
        "systemPrompt": system_prompt(SHOP_TOOLS),
        "tools": [{"name": tool.name, "description": tool.description} for tool in SHOP_TOOLS],
        "files": [{"path": path, "content": content} for path, content in sorted(FILES.items())],
        "runs": runs,
        "withoutStop": recording["without_stop"],
    }


def main() -> None:
    path = write_json(LESSON, "runs", build(), seed=SEED)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
