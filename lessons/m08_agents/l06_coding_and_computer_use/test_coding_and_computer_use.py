"""Tests for m08_agents/l06_coding_and_computer_use. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import pytest

from lessons.common.export import read_json
from lessons.common.llm import Message, ScriptedLLM, ToolCall
from lessons.m08_agents.l06_coding_and_computer_use import export
from lessons.m08_agents.l06_coding_and_computer_use.agent import ToolError, run_agent
from lessons.m08_agents.l06_coding_and_computer_use.coding_agent import fix_the_bug
from lessons.m08_agents.l06_coding_and_computer_use.computer_use import (
    ELEMENTS,
    Screen,
    use_the_computer,
)
from lessons.m08_agents.l06_coding_and_computer_use.project import (
    BUGGY_LINE,
    FILES,
    RIGHT_FIX,
    WRONG_FIX,
)
from lessons.m08_agents.l06_coding_and_computer_use.sandbox import (
    SandboxError,
    Workspace,
    count_results,
    failed_tests,
)
from lessons.m08_agents.l06_coding_and_computer_use.skills import (
    SkillError,
    discover_skills,
    parse_skill,
    skills_metadata,
    token_report,
)
from lessons.m08_agents.l06_coding_and_computer_use.tools import coding_tools


@pytest.fixture(scope="module")
def coding_run():
    return fix_the_bug()


@pytest.mark.parametrize("path", ["../outside.txt", "/etc/passwd", "a/../../outside.txt"])
def test_workspace_refuses_paths_that_leave_it(path):
    with Workspace(FILES) as workspace, pytest.raises(SandboxError):
        workspace.resolve(path)


def test_workspace_is_removed_afterwards():
    with Workspace(FILES) as workspace:
        root = workspace.root
        assert workspace.list_files() == ["paging.py", "test_paging.py"]
    assert not root.exists()


def test_the_project_starts_with_two_failing_tests_and_the_obvious_fix_is_wrong():
    with Workspace(FILES) as workspace:
        before = workspace.run_tests()
        assert (before.passed, before.failed) == (3, 2)
        assert before.exit_code != 0
    with Workspace({**FILES, "paging.py": FILES["paging.py"].replace(BUGGY_LINE, WRONG_FIX)}) as w:
        wrong = w.run_tests()
        assert (wrong.passed, wrong.failed) == (4, 1)
        assert failed_tests(wrong.output) == ["test_page_count_when_items_fill_the_pages"]
    with Workspace({**FILES, "paging.py": FILES["paging.py"].replace(BUGGY_LINE, RIGHT_FIX)}) as w:
        assert w.run_tests().exit_code == 0


def test_count_results_reads_the_summary_line():
    assert count_results("...\n2 failed, 3 passed") == (3, 2)
    assert count_results("5 passed") == (5, 0)


def test_edit_file_needs_exactly_one_match():
    with Workspace({"notes.txt": "one\ntwo\ntwo\n"}) as workspace:
        tools = coding_tools(workspace)
        agent_tools = {name: tool.run for name, tool in tools.items()}
        assert agent_tools["edit_file"]("notes.txt", "one", "1") == "Edited notes.txt at line 1."
        with pytest.raises(ToolError, match="was not found"):
            agent_tools["edit_file"]("notes.txt", "three", "3")
        with pytest.raises(ToolError, match="matches 2 places"):
            agent_tools["edit_file"]("notes.txt", "two", "2")
        assert agent_tools["read_file"]("notes.txt").splitlines()[0] == "  1 | 1"


def test_tool_errors_go_back_to_the_model_instead_of_crashing_the_loop():
    llm = ScriptedLLM(
        [
            Message.assistant(tool_calls=[ToolCall("c1", "read_file", {"path": "../secret"})]),
            Message.assistant(tool_calls=[ToolCall("c2", "read_file", {"file": "paging.py"})]),
            lambda messages: f"I saw: {messages[-1].content[:6]}",
        ]
    )
    with Workspace(FILES) as workspace:
        run = run_agent(llm, "system", "task", coding_tools(workspace))
    results = [step.text for step in run.steps if step.kind == "tool_result"]
    assert results[0].startswith("Error: '../secret' is outside the workspace")
    assert results[1].startswith("Error: wrong arguments for read_file")
    assert run.answer == "I saw: Error:"


def test_the_loop_stops_at_max_steps():
    call = Message.assistant(tool_calls=[ToolCall("c", "list_files", {})])
    with Workspace(FILES) as workspace:
        run = run_agent(
            ScriptedLLM([call], loop=True), "s", "t", coding_tools(workspace), max_steps=3
        )
    assert run.answer is None
    assert run.model_calls == 3


def test_the_agent_fixes_the_bug_after_a_wrong_first_attempt(coding_run):
    run, files = coding_run
    assert RIGHT_FIX in files["paging.py"]
    assert files["test_paging.py"] == FILES["test_paging.py"]  # it never touched the tests
    tests = [
        count_results(s.text)
        for s in run.steps
        if s.kind == "tool_result" and s.tool == "run_tests"
    ]
    assert tests == [(3, 2), (4, 1), (5, 0)]
    assert run.model_calls == 9
    assert "5 tests pass" in run.answer


def test_the_context_only_grows(coding_run):
    sizes = [step.context_tokens for step in coding_run[0].steps]
    assert sizes == sorted(sizes)
    assert sizes[-1] > 3 * sizes[0]


def test_skills_follow_the_specification_and_load_on_demand(coding_run):
    skills = discover_skills()
    assert {"fix-failing-test", "write-changelog"} <= {skill.name for skill in skills}
    assert all(skill.name in skills_metadata(skills) for skill in skills)
    assert all(skill.body not in coding_run[0].messages[0].content for skill in skills)
    report = token_report(skills, ["fix-failing-test"])
    assert report["metadata_tokens"] < report["loaded_body_tokens"] < report["all_bodies_tokens"]
    loaded = [
        s.arguments["name"] for s in coding_run[0].steps if s.tool == "load_skill" and s.arguments
    ]
    assert loaded == ["fix-failing-test"]


def test_a_skill_whose_name_does_not_match_its_folder_is_rejected(tmp_path):
    folder = tmp_path / "my-skill"
    folder.mkdir()
    (folder / "SKILL.md").write_text("---\nname: other-name\ndescription: x\n---\nbody\n")
    with pytest.raises(SkillError, match="must match the folder name"):
        parse_skill(folder)
    (folder / "SKILL.md").write_text("---\nname: My_Skill\ndescription: x\n---\nbody\n")
    with pytest.raises(SkillError, match="lowercase"):
        parse_skill(folder)


def test_a_click_only_reaches_the_element_under_it():
    screen = Screen()
    box = next(e for e in ELEMENTS if e.id == "dark_box")
    label = next(e for e in ELEMENTS if e.id == "dark_label")
    screen.left_click(list(label.center))
    assert screen.dark_mode is False  # the words are not the checkbox
    screen.left_click(list(box.center))
    assert screen.dark_mode is True
    screen.type("lost")  # nothing is focused
    assert screen.name == ""


def test_the_computer_use_agent_misses_once_and_recovers():
    run, screen = use_the_computer()
    assert screen.state() == {"name": "Ada", "dark_mode": True, "saved": True, "focus": None}
    clicks = [
        s.arguments["coordinate"] for s in run.steps if s.tool == "left_click" and s.arguments
    ]
    assert [screen.hit(c) for c in clicks] == ["name", "dark_label", "dark_box", "save"]


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    files = [tmp_data_dir / export.LESSON / name for name in ("replay.json", "screen.json")]
    first = [file.read_bytes() for file in files]
    export.main()
    assert [file.read_bytes() for file in files] == first
    assert sum(len(payload) for payload in first) < 300_000

    replay = read_json(export.LESSON, "replay")
    assert len(replay["versions"]) == 3
    assert replay["summary"]["test_runs"][-1] == {"passed": 5, "failed": 0, "failing": []}
    assert all(0 <= step["version"] < 3 for step in replay["steps"])
    screen = read_json(export.LESSON, "screen")
    assert screen["summary"]["missed_clicks"] == 1
    assert screen["steps"][-1]["state"]["saved"] is True
