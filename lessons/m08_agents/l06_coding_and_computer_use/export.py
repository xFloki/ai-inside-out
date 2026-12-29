"""Export the data that the "Coding agents and computer use" page shows.

    uv run python -m lessons.m08_agents.l06_coding_and_computer_use.export

Writes to web/public/data/m08_agents/l06_coding_and_computer_use/. Running it twice gives
identical files (the test output is normalized: no run times, no temporary paths).

* replay.json: the coding agent's run, step by step. ``versions`` holds paging.py as it
  was at the start and after each edit, and every step says which version is current.
* screen.json: the computer-use run on the toy screen, one entry per action.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l06_coding_and_computer_use import coding_agent, computer_use
from lessons.m08_agents.l06_coding_and_computer_use.project import FILES
from lessons.m08_agents.l06_coding_and_computer_use.sandbox import count_results, failed_tests
from lessons.m08_agents.l06_coding_and_computer_use.skills import discover_skills, token_report

LESSON = "m08_agents/l06_coding_and_computer_use"
SEED = 0
EDITED_FILE = "paging.py"


def build_replay() -> dict:
    run, final_files = coding_agent.fix_the_bug()
    versions = [FILES[EDITED_FILE]]
    steps, test_runs, pending_edit = [], [], None
    for step in run.steps:
        item = {k: v for k, v in asdict(step).items() if v not in ("", None)}
        if step.kind == "tool_call" and step.tool == "edit_file":
            pending_edit = step.arguments
        if (
            step.kind == "tool_result"
            and step.tool == "edit_file"
            and step.text.startswith("Edited")
        ):
            versions.append(versions[-1].replace(pending_edit["old"], pending_edit["new"]))
            item["edit"] = {"line": int(step.text.rstrip(".").split()[-1]), **pending_edit}
        if step.kind == "tool_result" and step.tool == "run_tests":
            passed, failed = count_results(step.text)
            item["tests"] = {"passed": passed, "failed": failed, "failing": failed_tests(step.text)}
            test_runs.append(item["tests"])
        item["version"] = len(versions) - 1
        steps.append(item)
    assert versions[-1] == final_files[EDITED_FILE], "replayed edits must match the real file"
    loaded = [
        s.arguments["name"] for s in run.steps if s.kind == "tool_call" and s.tool == "load_skill"
    ]
    return {
        "task": coding_agent.TASK,
        "system": run.messages[0].content,
        "files": FILES,
        "edited_file": EDITED_FILE,
        "versions": versions,
        "skills": token_report(discover_skills(), loaded),
        "steps": steps,
        "answer": run.answer,
        "summary": {
            "steps": len(steps),
            "model_calls": run.model_calls,
            "test_runs": test_runs,
            "edits": len(versions) - 1,
            "context_tokens": run.steps[-1].context_tokens,
        },
    }


def build_screen() -> dict:
    """Replay the computer-use run on a second screen to record the state after each action."""
    run, _ = computer_use.use_the_computer()
    screen = computer_use.Screen()
    tools = computer_use.computer_tools(screen)
    steps, thought = [], ""
    for step in run.steps:
        if step.kind == "thought":
            thought = step.text
        if step.kind != "tool_call":
            continue
        arguments = step.arguments or {}
        tools[step.tool].run(**arguments)
        item = {"call": step.call, "thought": thought, "action": step.tool, **arguments}
        if "coordinate" in arguments:
            item["hit"] = screen.hit(arguments["coordinate"])
        steps.append({**item, "state": screen.state()})
    width, height = computer_use.SCREEN_SIZE
    return {
        "task": computer_use.TASK,
        "size": {"width": width, "height": height},
        "elements": [asdict(e) for e in computer_use.ELEMENTS],
        "steps": steps,
        "answer": run.answer,
        "summary": {
            "model_calls": run.model_calls,
            "screenshots": sum(s["action"] == "screenshot" for s in steps),
            "clicks": sum(s["action"] == "left_click" for s in steps),
            "missed_clicks": sum(s.get("hit") == "dark_label" for s in steps),
        },
    }


def main() -> None:
    seed_everything(SEED)
    replay = write_json(LESSON, "replay", build_replay(), seed=SEED)
    screen = write_json(LESSON, "screen", build_screen(), seed=SEED)
    for path in (replay, screen):
        print(f"wrote {path} ({path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
