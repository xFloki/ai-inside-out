"""A tiny coding agent fixes a real bug: the loop, four tools, one skill and a test runner.

The project in ``project.py`` has a bug that makes 2 of its 5 tests fail. The agent
loads a skill, runs the tests, reads the code, edits it, and runs the tests again
until they pass. Its first fix is wrong, and the tests are what tell it so.

The model is **scripted**: ``scripted_model()`` is a list of small functions, one
per turn, that decide the next action. Each one reads the real result of the
previous tool call (the real failing test names, the real file contents), and the
files are really edited and the tests really run in a subprocess. So the
observations in the log are genuine; the judgment that picks each action is written
by hand, which is the part a real model supplies.

Run the demo from the repository root:

    uv run python -m lessons.m08_agents.l06_coding_and_computer_use.coding_agent
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence

from lessons.common.llm import LLM, Message, ScriptedLLM, ToolCall
from lessons.m08_agents.l06_coding_and_computer_use.agent import Run, run_agent
from lessons.m08_agents.l06_coding_and_computer_use.project import FILES, RIGHT_FIX, WRONG_FIX
from lessons.m08_agents.l06_coding_and_computer_use.sandbox import (
    Workspace,
    count_results,
    failed_tests,
)
from lessons.m08_agents.l06_coding_and_computer_use.skills import (
    discover_skills,
    load_skill_tool,
    skills_metadata,
)
from lessons.m08_agents.l06_coding_and_computer_use.tools import coding_tools

SYSTEM = (
    "You are a coding agent working in a project folder. Use the tools to inspect files, "
    "edit them and run the tests. Never edit a test to make it pass."
)
TASK = "The tests are failing. Find the bug and fix it."


def _last_result(messages: Sequence[Message]) -> str:
    return next(m.content for m in reversed(messages) if m.role == "tool")


def _act(n: int, thought: str, tool: str, **arguments: str) -> Message:
    return Message.assistant(thought, [ToolCall(f"call_{n}", tool, arguments)])


# region: script
def scripted_model() -> ScriptedLLM:
    """The stand-in model: one function per turn, each reading the latest real tool result."""

    def reproduce(messages: Sequence[Message]) -> Message:
        return _act(2, "The skill says to reproduce first. Running the tests.", "run_tests")

    def read_code(messages: Sequence[Message]) -> Message:
        names = failed_tests(_last_result(messages))
        thought = f"{len(names)} tests fail: {' and '.join(names)}. Let me see what is here."
        return _act(3, thought, "list_files")

    def open_source(messages: Sequence[Message]) -> Message:
        files = _last_result(messages).splitlines()
        source = next(name for name in files if not name.startswith("test_"))
        return _act(4, f"The tests import from {source}. Reading it.", "read_file", path=source)

    def first_fix(messages: Sequence[Message]) -> Message:
        listing = _last_result(messages)
        line = re.search(r"^ *\d+ \| (.*n_items // per_page.*)$", listing, flags=re.MULTILINE)[1]
        thought = "page_count floors the division, so 7 items at 3 per page give 2. Add a page."
        return _act(5, thought, "edit_file", path="paging.py", old=line, new=WRONG_FIX)

    def rerun(n: int) -> Callable[[Sequence[Message]], Message]:
        return lambda messages: _act(n, "Rerunning the whole suite.", "run_tests")

    def second_fix(messages: Sequence[Message]) -> Message:
        output = _last_result(messages)
        name = failed_tests(output)[0]
        assertion = re.search(r"^E +(assert .*)$", output, flags=re.MULTILINE)[1]
        thought = (
            f"The two failures are gone, but {name} now fails with `{assertion}`. Adding 1 "
            "is wrong when the items fill the pages exactly. Round up instead."
        )
        return _act(7, thought, "edit_file", path="paging.py", old=WRONG_FIX, new=RIGHT_FIX)

    def answer(messages: Sequence[Message]) -> str:
        passed, failed = count_results(_last_result(messages))
        return (
            f"Fixed: {passed} tests pass, {failed} fail. page_count used floor division, so a "
            "partly filled last page was not counted. It now rounds up."
        )

    return ScriptedLLM(
        [
            _act(
                1,
                "Failing tests: there is a skill for that.",
                "load_skill",
                name="fix-failing-test",
            ),
            reproduce,
            read_code,
            open_source,
            first_fix,
            rerun(6),
            second_fix,
            rerun(8),
            answer,
        ]
    )


# endregion


def fix_the_bug(llm: LLM | None = None) -> tuple[Run, dict[str, str]]:
    """Run the coding agent on a fresh copy of the buggy project. Returns the log and the files."""
    skills = discover_skills()
    with Workspace(FILES) as workspace:
        tools = coding_tools(workspace)
        tools["load_skill"] = load_skill_tool(skills)
        system = f"{SYSTEM}\n\n{skills_metadata(skills)}"
        run = run_agent(llm or scripted_model(), system, TASK, tools, max_steps=12)
        return run, workspace.read_files()


def main() -> None:
    run, files = fix_the_bug()
    for step in run.steps:
        if step.kind == "tool_call":
            shown = ", ".join(f"{k}={v!r}" for k, v in (step.arguments or {}).items())
            print(f"{step.call:>2}  {step.tool}({shown})")
        elif step.kind == "tool_result":
            last = step.text.splitlines()[-1] if step.text else ""
            print(f"      -> {last[:88]}   [context: {step.context_tokens} tokens]")
        else:
            print(f"{step.call:>2}  {step.kind}: {step.text}")
    fixed = next(line for line in files["paging.py"].splitlines() if "per_page - 1" in line)
    print(f"\npaging.py now says: {fixed.strip()}")


if __name__ == "__main__":
    main()
