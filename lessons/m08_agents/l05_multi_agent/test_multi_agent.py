"""Tests for m08_agents/l05_multi_agent. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import pytest

from lessons.common.export import read_json
from lessons.common.llm import Message, ScriptedLLM, ToolCall, ToolSpec
from lessons.m08_agents.l05_multi_agent import a2a, export, tasks
from lessons.m08_agents.l05_multi_agent.agents import (
    SECONDS_PER_CALL,
    SECONDS_PER_OUTPUT_TOKEN,
    Trace,
    count_tokens,
    make_delegate,
    model_seconds,
    run_agent,
    summarize,
    timed_tool,
)
from lessons.m08_agents.l05_multi_agent.tasks import (
    MODES,
    check_code,
    run,
    write_parse_line,
    write_total,
)

ECHO = ToolSpec(
    "echo", "Repeat the text.", {"type": "object", "properties": {"text": {"type": "string"}}}
)


def delegate_call(call_id: str, name: str) -> ToolCall:
    brief = {"name": name, "objective": f"do {name}", "output_format": "one word"}
    return ToolCall(call_id, "delegate", {**brief, "tools": "none", "boundaries": "none"})


def test_token_count_is_about_four_characters_per_token():
    messages = [Message.system("x" * 40), Message.user("y" * 80)]
    assert count_tokens(messages) == 10 + 20


def test_a_model_call_takes_a_fixed_time_plus_time_per_output_token():
    assert model_seconds(100) == pytest.approx(SECONDS_PER_CALL + 100 * SECONDS_PER_OUTPUT_TOKEN)


def test_tool_calls_of_one_turn_overlap_on_the_clock():
    two_calls = Message.assistant(
        tool_calls=[ToolCall("a", "echo", {"text": "one"}), ToolCall("b", "echo", {"text": "two"})]
    )
    llm, trace = ScriptedLLM([two_calls, "done"]), Trace()
    tools = {"echo": timed_tool(ECHO, lambda text: text, seconds=3.0)}
    _, end = run_agent(llm, "agent", "system", "task", tools, trace)
    model_events = [event for event in trace.events if event.kind == "model"]
    waited = model_events[1].t_start - model_events[0].t_end
    assert waited == pytest.approx(3.0)  # the max of the two, not their sum
    assert end == pytest.approx(model_events[1].t_end)


def test_a_subagent_starts_from_a_fresh_context_and_returns_one_message():
    replies = [
        Message.assistant("secret plan of the lead", [delegate_call("c1", "helper")]),
        "the helper's answer",  # the subagent's only turn
        lambda messages: f"lead got: {messages[-1].content}",
    ]
    llm, trace = ScriptedLLM(replies), Trace()
    tools = {"delegate": make_delegate(llm, "SUB SYSTEM", {}, trace)}
    answer, _ = run_agent(llm, "lead", "LEAD SYSTEM", "lead task", tools, trace)

    subagent_saw = llm.calls[1].messages
    assert [m.role for m in subagent_saw] == ["system", "user"]
    assert subagent_saw[0].content == "SUB SYSTEM"
    assert "secret plan" not in subagent_saw[1].content
    assert "lead task" not in subagent_saw[1].content
    assert subagent_saw[1].content.startswith("Objective: do helper")
    assert answer == "lead got: the helper's answer"
    assert [event.kind for event in trace.events] == [
        "model",
        "delegate",
        "model",
        "return",
        "model",
    ]


def test_parallel_subagents_finish_at_the_slowest_one():
    replies = [
        Message.assistant(tool_calls=[delegate_call("c1", "short"), delegate_call("c2", "long")]),
        "x" * 40,  # 10 tokens
        "x" * 400,  # 100 tokens
        "done",
    ]
    llm, trace = ScriptedLLM(replies), Trace()
    tools = {"delegate": make_delegate(llm, "s", {}, trace)}
    run_agent(llm, "lead", "s", "t", tools, trace)
    lead_first, lead_last = (e for e in trace.events if e.kind == "model" and e.agent == "lead")
    assert lead_last.t_start - lead_first.t_end == pytest.approx(model_seconds(100))
    assert summarize(trace).per_agent["long"]["model_calls"] == 1


def test_broad_task_every_mode_finds_the_same_answer():
    for mode in ("single_steps", "single_parallel", "multi"):
        _, answer, _, ok, _ = run("broad", mode)
        assert ok
        assert answer.endswith("Recommendation: Brisk-Embed.")


def test_broad_task_trade_offs():
    steps, parallel, multi = (
        run("broad", m)[2] for m in ("single_steps", "single_parallel", "multi")
    )
    # Subagents keep the raw pages out of the lead's context ...
    assert multi.lead_peak_context < parallel.lead_peak_context / 2
    # ... and cost more tokens and more time than one agent that batches its tool calls,
    assert multi.total_tokens > 1.5 * parallel.total_tokens
    assert multi.seconds > parallel.seconds
    # but less of both than one agent that reads one page per turn.
    assert multi.total_tokens < steps.total_tokens
    assert multi.seconds < steps.seconds
    assert (steps.model_calls, parallel.model_calls, multi.model_calls) == (10, 2, 8)


def test_the_guess_depends_on_what_is_in_the_context():
    assert 'record["value"]' in write_total("Write total(records).")
    assert 'record["amount"]' in write_total(write_parse_line())


def test_a_brief_that_fixes_the_record_format_saves_the_parallel_run(monkeypatch):
    """The solution of the exercise "Write the brief that would have saved it"."""
    line = "A record is a dict with the keys `name` (str) and `amount` (float)."
    plain = tasks._brief
    monkeypatch.setattr(tasks, "_brief", lambda name, **f: plain(name, **{**f, "context": line}))
    *_, ok, outcome = run("coupled", "multi")
    assert ok
    assert outcome == "total = 50.0"


def test_coupled_task_fails_only_when_the_decision_is_not_shared():
    verdicts = {mode: run("coupled", mode)[3:] for mode in ("single", "multi", "multi_shared")}
    assert verdicts["single"] == (True, "total = 50.0")
    assert verdicts["multi"] == (False, "KeyError: 'value'")
    assert verdicts["multi_shared"] == (True, "total = 50.0")
    shared, separate = run("coupled", "multi_shared")[2], run("coupled", "multi")[2]
    assert shared.total_tokens > separate.total_tokens  # sharing context is not free
    assert shared.seconds > separate.seconds  # and the two subagents no longer overlap


def test_check_code_runs_the_code_it_is_given():
    good = "```python\ndef parse_line(line):\n    return float(line.split(',')[1])\n```\n"
    good += "```python\ndef total(records):\n    return sum(records)\n```"
    assert check_code(good) == (True, "total = 50.0")
    assert check_code("no code here")[0] is False


def test_a2a_round_trip_has_the_protocol_shapes():
    request = a2a.request_for("Objective: Find the facts about Pico-Embed.")
    assert request["method"] == "SendMessage"
    assert request["params"]["message"]["role"] == "ROLE_USER"
    task = a2a.send_message(request)["result"]["task"]
    assert task["status"]["state"] == "TASK_STATE_COMPLETED"
    assert task["artifacts"][0]["parts"][0]["text"].startswith("Pico-Embed: Apache-2.0")
    required = ("name", "description", "version", "supportedInterfaces", "capabilities", "skills")
    assert all(key in a2a.AGENT_CARD for key in required)


def test_export_is_reproducible_and_consistent(tmp_data_dir):
    export.main()
    files = [tmp_data_dir / export.LESSON / name for name in ("runs.json", "a2a.json")]
    first = [file.read_bytes() for file in files]
    export.main()
    assert [file.read_bytes() for file in files] == first
    assert sum(len(payload) for payload in first) < 300_000

    data = read_json(export.LESSON, "runs")
    assert [(r["task"], r["mode"]) for r in data["runs"]] == list(MODES)
    for item in data["runs"]:
        assert item["agents"][0] in ("agent", "lead")
        assert all(event["agent"] in item["agents"] for event in item["events"])
        starts = [
            event["t_start"] for event in item["events"] if event["agent"] == item["agents"][0]
        ]
        assert starts == sorted(starts)
        assert item["summary"]["seconds"] == max(event["t_end"] for event in item["events"])


@pytest.mark.parametrize(
    "line",
    [
        "A record is a dict with the keys `name` (str) and `amount` (float).",
        'Use the key "amount" for the number.',
        "A record is a dict with keys 'name' and 'amount'.",
        'parse_line returns {"name": "Ada", "amount": 42.5}.',
    ],
)
def test_a_brief_that_names_the_field_works_in_any_wording(line):
    """The page's exercise: different good briefs all have to work."""
    assert 'record["amount"]' in write_total(f"Write total(records). {line}")


@pytest.mark.parametrize(
    "line",
    [
        "A record is a dict with the keys `name` (str) and `price` (float).",
        'parse_line returns {"name": "Ada", "value": 42.5}.',
    ],
)
def test_any_agreed_name_in_both_briefs_saves_the_program(line, monkeypatch):
    original = tasks._brief

    def brief(name, **fields):
        fields["objective"] += f" {line}"
        return original(name, **fields)

    monkeypatch.setattr(tasks, "_brief", brief)
    assert run("coupled", "multi")[3:] == (True, "total = 50.0")
