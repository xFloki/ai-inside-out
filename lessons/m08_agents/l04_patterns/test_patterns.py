"""Tests for m08_agents/l04_patterns. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from lessons.common.export import read_json
from lessons.common.llm import ScriptedLLM
from lessons.m08_agents.l04_patterns import export, tasks
from lessons.m08_agents.l04_patterns.async_sections import sections_async
from lessons.m08_agents.l04_patterns.patterns import (
    chain,
    evaluate_optimize,
    orchestrate,
    parallel_sections,
    parallel_vote,
    route,
)
from lessons.m08_agents.l04_patterns.tasks import CASES, run_all, run_case
from lessons.m08_agents.l04_patterns.tracing import (
    BASE_SECONDS,
    SECONDS_PER_TOKEN,
    TracingLLM,
    ask,
    parallel,
    summarize,
)


def test_chain_feeds_each_output_into_the_next_prompt():
    llm = ScriptedLLM(["ONE", "TWO"])
    steps = [("a", "first: {input}"), ("b", "second: {input}")]
    assert chain(llm, "start", steps) == "TWO"
    assert [call.messages[-1].content for call in llm.calls] == ["first: start", "second: ONE"]


def test_a_failed_gate_stops_the_chain_and_saves_the_later_calls():
    llm = ScriptedLLM(["no version here", "never asked"])
    steps = [("a", "{input}"), ("b", "{input}")]
    assert chain(llm, "start", steps, {"a": lambda text: "2.4" in text}) is None
    assert len(llm.calls) == 1


def test_route_sends_the_input_to_the_prompt_of_its_label():
    llm = ScriptedLLM(["billing", "refund on its way"])
    routes = {"billing": "BILLING: {input}", "technical": "TECH: {input}"}
    assert route(llm, "charged twice", routes, fallback="technical") == (
        "billing",
        "refund on its way",
    )
    assert llm.calls[1].messages[-1].content == "BILLING: charged twice"


def test_route_falls_back_when_the_model_invents_a_label():
    llm = ScriptedLLM(["sales", "hello"])
    routes = {"billing": "BILLING: {input}", "general": "GENERAL: {input}"}
    label, _ = route(llm, "any discounts?", routes, fallback="general")
    assert label == "general"
    assert llm.calls[1].messages[-1].content == "GENERAL: any discounts?"


def test_sections_makes_one_call_per_section_and_joins_them_in_code():
    llm = ScriptedLLM(["safe", "fast"])
    result = parallel_sections(llm, "x = 1", {"security": "S {input}", "speed": "P {input}"})
    assert result == "security: safe\nspeed: fast"
    assert len(llm.calls) == 2


@pytest.mark.parametrize(
    ("replies", "decision"),
    [(["YES", "YES", "NO"], True), (["YES", "NO", "NO"], False), (["yes.", "Yes", "YES"], True)],
)
def test_vote_is_a_majority_counted_in_code(replies, decision):
    llm = ScriptedLLM(replies)
    assert parallel_vote(llm, "comment", ["{input}"] * 3)[0] is decision


def test_vote_threshold_can_be_stricter_than_a_majority():
    llm = ScriptedLLM(["YES", "YES", "NO"])
    assert parallel_vote(llm, "comment", ["{input}"] * 3, min_yes=3)[0] is False


def test_orchestrator_runs_exactly_the_subtasks_the_model_listed():
    llm = ScriptedLLM(["- part A\n- part B\n- part C", "a", "b", "c", "abc"])
    assert orchestrate(llm, "big task") == "abc"
    assert len(llm.calls) == 5  # 1 plan + 3 workers + 1 synthesis
    worker_prompts = [call.messages[-1].content for call in llm.calls[1:4]]
    assert ["Your subtask: part " + x in p for x, p in zip("ABC", worker_prompts)] == [True] * 3
    assert "- part B: b" in llm.calls[4].messages[-1].content


def test_orchestrator_caps_the_number_of_workers():
    llm = ScriptedLLM(["1\n2\n3\n4\n5\n6", "a", "b", "done"])
    orchestrate(llm, "big task", max_workers=2)
    assert len(llm.calls) == 4


def test_evaluator_loop_stops_on_pass_and_feeds_the_critique_back():
    llm = ScriptedLLM(["draft 1", "Too long.", "draft 2", "PASS"])
    assert evaluate_optimize(llm, "a tagline", "short") == ("draft 2", True, 2)
    second_generate = llm.calls[2].messages[-1].content
    assert "draft 1" in second_generate
    assert "Too long." in second_generate


def test_evaluator_loop_gives_up_after_max_rounds():
    llm = ScriptedLLM(["d", "Still wrong."], loop=True)
    assert evaluate_optimize(llm, "a tagline", "short", max_rounds=3) == ("d", False, 3)
    assert len(llm.calls) == 6


def test_simulated_clock_adds_sequential_calls_and_takes_the_max_of_parallel_ones():
    short, long = "x" * 40, "x" * 400  # 10 and 100 output tokens at 4 characters per token
    t_short = BASE_SECONDS + SECONDS_PER_TOKEN * 10  # 0.6 s
    t_long = BASE_SECONDS + SECONDS_PER_TOKEN * 100  # 2.4 s

    sequential = TracingLLM(ScriptedLLM([short, long]))
    ask(sequential, "a", "go")
    ask(sequential, "b", "go")
    assert summarize(sequential.events).seconds == pytest.approx(t_short + t_long)

    together = TracingLLM(ScriptedLLM([short, long]))
    with parallel(together):
        ask(together, "a", "go")
        ask(together, "b", "go")
    assert summarize(together.events).seconds == pytest.approx(t_long)
    assert {event.group for event in together.events} == {1}
    assert summarize(together.events).tokens == summarize(sequential.events).tokens


def test_the_recorded_runs_take_the_paths_the_page_describes():
    outcomes = {(run.pattern, run.case): run.outcome for run in run_all()}
    assert outcomes["chain", "clear"] == "passed the gate"
    assert outcomes["chain", "vague"] == "stopped at the gate"
    assert outcomes["route", "discount"] == "routed to general"  # the model said "sales"
    assert outcomes["vote", "insult"] == "2 of 3 voted to hide"
    assert outcomes["orchestrate", "faq"] == "2 workers"
    assert outcomes["orchestrate", "guide"] == "4 workers"
    assert outcomes["evaluate", "dark_mode"] == "accepted in round 1"
    assert outcomes["evaluate", "offline"] == "accepted in round 3"
    assert outcomes["evaluate", "encryption"] == "not accepted after 3 rounds"


def test_parallel_patterns_cost_the_same_tokens_but_less_time_than_a_chain_would():
    run = run_case("sections", "find_user")
    calls = [event for event in run.events if event.kind == "llm"]
    one_after_another = sum(event.t_end - event.t_start for event in calls)
    assert summarize(run.events).seconds == pytest.approx(max(e.t_end for e in calls))
    assert summarize(run.events).seconds < one_after_another / 2


def test_export_is_reproducible_and_every_step_has_a_node(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "patterns.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    assert len(first) < 200_000

    data = read_json(export.LESSON, "patterns")
    assert [p["id"] for p in data["patterns"]] == list(CASES)
    for pattern in data["patterns"]:
        ids = {node["id"] for node in pattern["nodes"]}
        assert all(edge["from"] in ids and edge["to"] in ids for edge in pattern["edges"])
        assert len(pattern["runs"]) == len(CASES[pattern["id"]][1])
        for run in pattern["runs"]:
            assert all(step["node"] in ids for step in run["steps"])
            assert run["summary"]["calls"] == sum(s["kind"] == "llm" for s in run["steps"])


def test_async_sections_start_every_call_before_any_answer_arrives():
    started, all_started = [], asyncio.Event()

    async def create(*, messages, **_):
        started.append(messages[0]["content"])
        if len(started) == 3:
            all_started.set()
        await asyncio.wait_for(all_started.wait(), timeout=1)  # one by one, this would time out
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=messages[0]["content"])])

    client = SimpleNamespace(messages=SimpleNamespace(create=create))
    sections = {"a": "A {input}", "b": "B {input}", "c": "C {input}"}
    review = asyncio.run(sections_async(client, "code", sections))
    assert review == "a: A code\nb: B code\nc: C code"


def test_a_run_that_hits_the_round_cap_does_not_end_at_the_accepted_text():
    ends = {(p["id"], r["id"]): r["end"] for p in export.build()["patterns"] for r in p["runs"]}
    assert ends["evaluate", "encryption"] == "stop"
    assert ends["evaluate", "offline"] == "out"
    assert ends["chain", "vague"] == "stop"


def test_the_vote_corrects_one_wrong_voter():
    """The harsh comment: asked alone, the first voter would hide it. The majority keeps it."""
    llm = tasks.scripted_model()
    hide, votes = parallel_vote(llm, tasks.COMMENTS["harsh"], tasks.VOTERS)
    assert votes == [True, False, False]
    assert hide is False
