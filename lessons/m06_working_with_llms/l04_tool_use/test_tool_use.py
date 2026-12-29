"""Tests for m06_working_with_llms/l04_tool_use. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import json

import pytest

from lessons.common.export import read_json
from lessons.common.llm import (
    INVALID_ARGUMENTS_KEY,
    Message,
    ScriptedLLM,
    ToolCall,
    parse_tool_call_tags,
)
from lessons.m06_working_with_llms.l04_tool_use import export
from lessons.m06_working_with_llms.l04_tool_use.tool_use import (
    DEMO_TOOLS,
    ToolLoopLimitError,
    calculate,
    execute,
    get_weather,
    run_tool_loop,
    scripted_demo_llm,
    tool,
    validate_arguments,
)

TOOLS = {t.spec.name: t for t in DEMO_TOOLS}
WEATHER_SCHEMA = TOOLS["get_weather"].spec.parameters


def test_schema_is_built_from_the_signature():
    spec = tool(get_weather).spec
    assert spec.name == "get_weather"
    assert spec.description == "Get the current temperature and sky conditions for a city."
    assert spec.parameters == {
        "type": "object",
        "properties": {
            "city": {"type": "string"},
            "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
        },
        "required": ["city"],  # `unit` has a default, so it is optional
    }

    def scale(value: float, times: int, verbose: bool = False) -> float:
        """Multiply."""
        return value * times

    assert tool(scale).spec.parameters["properties"] == {
        "value": {"type": "number"},
        "times": {"type": "integer"},
        "verbose": {"type": "boolean"},
    }


@pytest.mark.parametrize(
    ("arguments", "problem"),
    [
        ({"city": "Paris"}, None),
        ({"city": "Paris", "unit": "fahrenheit"}, None),
        ({}, "missing required argument 'city'"),
        ({"city": "Paris", "country": "FR"}, "unexpected argument 'country'"),
        ({"city": 75}, "'city' must be of type string"),
        ({"city": "Paris", "unit": "kelvin"}, "'unit' must be one of ['celsius', 'fahrenheit']"),
        (
            {INVALID_ARGUMENTS_KEY: "{city: Paris"},
            "the arguments were not valid JSON: {city: Paris",
        ),
    ],
)
def test_validate_arguments(arguments, problem):
    assert validate_arguments(WEATHER_SCHEMA, arguments) == ([problem] if problem else [])


def test_validate_keeps_booleans_and_integers_apart():
    schema = {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"]}
    assert validate_arguments(schema, {"n": 3}) == []
    assert validate_arguments(schema, {"n": True}) == ["'n' must be of type integer"]
    number = {"type": "object", "properties": {"x": {"type": "number"}}, "required": []}
    assert validate_arguments(number, {"x": 3}) == []  # an integer is a valid number


def test_execute_returns_json_and_never_raises():
    ok = execute(ToolCall("c1", "get_weather", {"city": "oslo"}), TOOLS)
    assert json.loads(ok) == {"city": "Oslo", "temperature": -4, "unit": "celsius", "sky": "snow"}
    fahrenheit = execute(
        ToolCall("c2", "get_weather", {"city": "Sydney", "unit": "fahrenheit"}), TOOLS
    )
    assert json.loads(fahrenheit)["temperature"] == 75.2  # 24 °C × 9/5 + 32
    unknown_tool = json.loads(execute(ToolCall("c3", "send_email", {}), TOOLS))
    assert "unknown tool 'send_email'" in unknown_tool["error"]
    bad_arguments = json.loads(execute(ToolCall("c4", "get_weather", {"town": "Oslo"}), TOOLS))
    assert bad_arguments["error"] == "missing required argument 'city'; unexpected argument 'town'"
    crash = json.loads(execute(ToolCall("c5", "get_weather", {"city": "Atlantis"}), TOOLS))
    assert crash["error"].startswith("no weather data for 'Atlantis'. Known cities: Cairo")


def test_calculate_is_arithmetic_only():
    assert calculate("(31 - -4) * 2")["result"] == 70
    assert calculate("7 * 9 / 5 + 32")["result"] == pytest.approx(44.6)
    assert calculate("2 ** 10")["result"] == 1024
    for attack in ["__import__('os').system('ls')", "open('/etc/passwd')", "x + 1"]:
        with pytest.raises(ValueError, match="only numbers"):
            calculate(attack)
    assert "error" in json.loads(execute(ToolCall("c", "calculate", {"expression": "1 +"}), TOOLS))


def test_loop_runs_calls_and_feeds_results_back():
    llm = scripted_demo_llm()
    question = Message.user("How many degrees warmer is Cairo than Oslo right now?")
    conversation = run_tool_loop(llm, [question], DEMO_TOOLS)
    assert [m.role for m in conversation] == [
        "user",
        "assistant",  # two get_weather calls in one turn
        "tool",
        "tool",
        "assistant",  # calculate
        "tool",
        "assistant",  # the answer in words
    ]
    assert [m.tool_call_id for m in conversation if m.role == "tool"] == [
        "call_1",
        "call_2",
        "call_3",
    ]
    assert json.loads(conversation[5].content)["result"] == 35
    assert conversation[-1].content.startswith("Cairo is 35 °C warmer")
    # The model is called three times, and each call sees the whole conversation so far.
    assert [len(call.messages) for call in llm.calls] == [1, 4, 6]
    assert [t.name for t in llm.calls[0].tools] == ["get_weather", "calculate"]


def test_loop_lets_the_model_recover_from_an_error():
    llm = ScriptedLLM(
        [
            Message.assistant(tool_calls=[ToolCall("c1", "get_weather", {"location": "Lima"})]),
            lambda messages: (
                Message.assistant(tool_calls=[ToolCall("c2", "get_weather", {"city": "Lima"})])
                if "missing required argument 'city'" in messages[-1].content
                else "I give up."
            ),
            lambda messages: f"It is {json.loads(messages[-1].content)['temperature']} °C in Lima.",
        ]
    )
    conversation = run_tool_loop(llm, [Message.user("Weather in Lima?")], DEMO_TOOLS)
    assert "error" in json.loads(conversation[2].content)
    assert conversation[-1].content == "It is 19 °C in Lima."


def test_loop_stops_at_the_turn_limit():
    stuck = ScriptedLLM(
        [Message.assistant(tool_calls=[ToolCall("c", "get_weather", {"city": "Oslo"})])], loop=True
    )
    with pytest.raises(ToolLoopLimitError, match="after 3 turns"):
        run_tool_loop(stuck, [Message.user("Weather?")], DEMO_TOOLS, max_turns=3)
    assert len(stuck.calls) == 3


def test_recording_matches_the_code():
    recording = export.load_recording()
    export.check_recording(recording)  # raw outputs parse to the messages; tool results reproduce
    by_id = {scenario["id"]: scenario for scenario in recording["scenarios"]}
    assert set(by_id) == set(export.SCENARIOS)
    first_call = by_id["single_call"]["calls"][0]
    # The tool descriptions are plain text inside the prompt the model read...
    assert '"name": "get_weather"' in first_call["prompt"]
    # ...and the "tool call" is plain text the model wrote.
    assert first_call["output"].strip().startswith("<tool_call>")
    assert by_id["no_tool"]["calls"][0]["stop_reason"] == "end"
    assert len(by_id["no_tool"]["calls"]) == 1


def test_steps_follow_the_conversation():
    data = export.build()
    two = next(s for s in data["scenarios"] if s["id"] == "two_calls")
    assert [step["kind"] for step in two["steps"]] == [
        "question",
        "call",
        "call",
        "result",
        "result",
        "answer",
    ]
    calls = [step for step in two["steps"] if step["kind"] == "call"]
    results = [step for step in two["steps"] if step["kind"] == "result"]
    assert [c["id"] for c in calls] == [r["id"] for r in results]
    error = next(s for s in data["scenarios"] if s["id"] == "tool_error")
    assert [step["isError"] for step in error["steps"] if step["kind"] == "result"] == [True]


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "flows.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    data = read_json(export.LESSON, "flows")
    assert [t["name"] for t in data["tools"]] == ["get_weather", "calculate"]
    assert len(data["scenarios"]) == len(export.SCENARIOS)


@pytest.mark.parametrize(
    "expression", ["(-8) ** 0.5", "10 ** 5000", "9 ** 9 ** 9", "1 / 0", "1e999"]
)
def test_a_result_that_cannot_be_sent_back_is_an_error_too(expression):
    tools = {t.spec.name: t for t in DEMO_TOOLS}
    result = json.loads(execute(ToolCall("call_1", "calculate", {"expression": expression}), tools))
    assert set(result) == {"error"}


def test_broken_json_from_the_model_is_named_as_such():
    tools = {t.spec.name: t for t in DEMO_TOOLS}
    broken = '<tool_call>\n{"name": "calculate", "arguments": {"expression": "1 + 1"}\n</tool_call>'
    _, calls = parse_tool_call_tags(broken)
    assert "not valid JSON" in json.loads(execute(calls[0], tools))["error"]
