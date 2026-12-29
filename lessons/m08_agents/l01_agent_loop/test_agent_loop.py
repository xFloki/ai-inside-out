"""Tests for m08_agents/l01_agent_loop. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import csv
import io
import json

import pytest

from lessons.common.export import read_json
from lessons.common.llm import ScriptedLLM
from lessons.m08_agents.l01_agent_loop import export
from lessons.m08_agents.l01_agent_loop.agent_loop import (
    DEMO_TASK,
    FILES,
    SHOP_TOOLS,
    Step,
    act,
    calculate,
    parse_step,
    read_file,
    run_agent,
    scripted_demo_llm,
    system_prompt,
)

TOOLS = {tool.name: tool for tool in SHOP_TOOLS}


def test_parse_an_action():
    step = parse_step(
        'Thought: I need the prices.\nThey are in a file.\nAction: read_file\nAction Input: {"path": "prices.json"}'
    )
    assert step.thought == "I need the prices.\nThey are in a file."
    assert (step.action, step.action_input) == ("read_file", {"path": "prices.json"})
    assert step.final_answer is None


def test_parse_a_final_answer():
    step = parse_step("Thought: 5 + 10 = 15.\nFinal Answer: 15 bells.")
    assert (step.thought, step.action, step.final_answer) == ("5 + 10 = 15.", None, "15 bells.")


def test_parse_takes_only_the_first_action():
    # A model that runs ahead and writes its own future is cut back to one real step.
    text = (
        "Thought: list first.\nAction: list_files\nAction Input: {}\n"
        'Thought: then read.\nAction: read_file\nAction Input: {"path": "x"}\nFinal Answer: 42'
    )
    step = parse_step(text)
    assert (step.action, step.action_input, step.final_answer) == ("list_files", {}, None)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("I think the answer is 15.", "no 'Action:' line and no 'Final Answer:' line"),
        ("Thought: x\nAction: read_file\nAction Input: {path: prices.json}", "not valid JSON"),
        ('Thought: x\nAction: read_file\nAction Input: "prices.json"', "must be a JSON object"),
    ],
)
def test_parse_errors_say_what_to_fix(text, message):
    with pytest.raises(ValueError, match=message):
        parse_step(text)


def test_act_turns_everything_into_an_observation():
    assert act(Step("", "calculate", {"expression": "3 * 45 + 5 * 8 + 25"}), TOOLS) == "200"
    assert act(Step("", "delete_file", {}), TOOLS).startswith("Error: there is no tool named")
    assert "no file named 'march.csv'" in act(Step("", "read_file", {"path": "march.csv"}), TOOLS)
    assert "unexpected keyword argument" in act(Step("", "list_files", {"path": "."}), TOOLS)
    long = act(Step("", "read_file", {"path": "README.md"}), TOOLS, max_chars=40)
    assert long.startswith(FILES["README.md"][:40])
    assert long.endswith(f"[cut, {len(FILES['README.md']) - 40} more characters]")


def test_calculate_refuses_anything_but_arithmetic():
    assert calculate("(2 + 1) * 45") == "135"
    for expression in ["__import__('os')", "9**9**9", "open('x')", "a + 1"]:
        with pytest.raises(ValueError, match="only numbers"):
            calculate(expression)


def test_the_world_has_one_right_answer():
    """The answers the page calls correct, computed from the files without any model."""
    prices = json.loads(read_file("prices.json"))
    march = list(csv.DictReader(io.StringIO(read_file("orders/march.csv"))))
    april = list(csv.DictReader(io.StringIO(read_file("orders/april.csv"))))
    assert sum(int(row["quantity"]) * prices[row["product"]] for row in march) == 200
    bells = sum(int(row["quantity"]) for row in march + april if row["product"] == "bell")
    assert bells == 15
    assert prices["helmet"] == 45
    assert "helmets go up to 49 euros" in read_file("notes.md")


def test_run_agent_thinks_acts_and_observes():
    llm = scripted_demo_llm()
    run = run_agent(llm, DEMO_TASK, SHOP_TOOLS)
    assert run.outcome == "answered"
    assert run.answer == "The shop took 200 euros in March."
    assert [step.action for step in run.steps] == [
        "list_files",
        "read_file",
        "read_file",
        "calculate",
        None,
    ]
    assert run.steps[3].observation == "200"
    assert run.steps[-1].observation is None
    # Each call re-reads the whole history, so the prompt grows with every step...
    sizes = [step.input_tokens for step in run.steps]
    assert sizes == sorted(sizes)
    assert sizes[-1] > sizes[0]
    assert [len(call.messages) for call in llm.calls] == [2, 4, 6, 8, 10]
    # ...and every call stops the model before it can write an observation itself.
    assert all(call.options["stop"] == ("Observation:",) for call in llm.calls)
    assert llm.calls[1].messages[-1].content.startswith("Observation: README.md")
    assert "- read_file: Read one file." in llm.calls[0].messages[0].content


def test_run_agent_recovers_from_a_reply_it_cannot_parse():
    llm = ScriptedLLM(
        [
            "Let me look at the prices first.",
            'Thought: I must follow the format.\nAction: read_file\nAction Input: {"path": "prices.json"}',
            "Thought: The file says 45.\nFinal Answer: A helmet costs 45 euros.",
        ]
    )
    run = run_agent(llm, "What does a helmet cost?", SHOP_TOOLS)
    assert run.steps[0].action is None
    assert run.steps[0].observation.startswith("Error: Your reply had no 'Action:' line")
    assert run.answer == "A helmet costs 45 euros."
    assert len(run.steps) == 3


def test_run_agent_stops_at_the_step_limit():
    stuck = ScriptedLLM(
        ["Thought: Let me look again.\nAction: list_files\nAction Input: {}"], loop=True
    )
    run = run_agent(stuck, "What is Mara's phone number?", SHOP_TOOLS, max_steps=4)
    assert (run.outcome, run.answer, len(run.steps)) == ("step_limit", None, 4)
    assert len(stuck.calls) == 4


def test_system_prompt_lists_every_tool():
    prompt = system_prompt(SHOP_TOOLS)
    for tool in SHOP_TOOLS:
        assert f"- {tool.name}: {tool.description}" in prompt
    assert "Final Answer:" in prompt


def test_recording_matches_the_code():
    recording = export.load_recording()
    export.check_recording(recording)  # every recorded step replays to the same observation
    assert {run["id"] for run in recording["runs"]} == set(export.NOTES)


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "runs.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    data = read_json(export.LESSON, "runs")
    assert [tool["name"] for tool in data["tools"]] == ["list_files", "read_file", "calculate"]
    assert all(run["steps"] for run in data["runs"])
    assert {run["verdict"] for run in data["runs"]} <= {"correct", "wrong", "gave_up"}


def test_without_the_stop_sequence_the_model_invented_its_observations():
    invented = export.load_recording()["without_stop"]["raw"]
    assert "Observation:" in invented
    assert "555-1234" in invented
    assert not any("555-1234" in content for content in FILES.values())
