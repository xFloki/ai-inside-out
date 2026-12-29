"""Tests for the graph engine and the refund agent."""

from __future__ import annotations

import json
from dataclasses import asdict

import pytest

from lessons.common.export import read_json
from lessons.m08_agents.l08_agent_graphs import export
from lessons.m08_agents.l08_agent_graphs.graph import END, Checkpoint, Graph, edit
from lessons.m08_agents.l08_agent_graphs.refunds import (
    EDGES,
    MAX_DRAFTS,
    ORDERS,
    Payments,
    build,
    initial,
    run_ticket,
    run_with_crash,
    scripted_model,
)


def path(result):
    return [c.ran for c in result.history if c.ran]


def test_nodes_of_one_step_see_the_same_state():
    graph = Graph(start="fork")
    graph.node("fork", lambda s: {}, then=["a", "b"])
    graph.node("a", lambda s: {"a": s["n"] + 1}, then=END)
    graph.node("b", lambda s: {"b": s.get("a", "not there yet")}, then=END)
    history = graph.begin({"n": 1})
    assert graph.run(history) == "done"
    assert history[-1].state == {"n": 1, "a": 2, "b": "not there yet"}


def test_two_writes_to_one_key_need_a_reducer():
    graph = Graph(start="fork")
    graph.node("fork", lambda s: {}, then=["a", "b"])
    graph.node("a", lambda s: {"found": ["a"]}, then=END)
    graph.node("b", lambda s: {"found": ["b"]}, then=END)
    with pytest.raises(ValueError, match="reducer"):
        graph.run(graph.begin({"found": []}))
    graph.reducers["found"] = lambda old, new: old + new
    history = graph.begin({"found": []})
    graph.run(history)
    assert history[-1].state["found"] == ["a", "b"]


def test_parallel_branches_meet_once():
    result = run_ticket("lamp")
    assert any({"policy", "history"} <= set(step) for step in path(result))
    assert path(result).count(("decide",)) == 1


def test_a_node_cannot_change_an_old_checkpoint():
    graph = Graph(start="a")
    graph.node("a", lambda s: s["items"].append(1) or {"n": len(s["items"])}, then=END)
    history = graph.begin({"items": []})
    graph.run(history)
    assert history[0].state["items"] == []


def test_a_loop_without_a_limit_is_stopped():
    graph = Graph(start="a")
    graph.node("a", lambda s: {}, then="a")
    with pytest.raises(RuntimeError, match="loop"):
        graph.run(graph.begin({}), max_steps=5)


def test_the_check_sends_a_draft_back_once_and_never_more_than_the_limit():
    assert run_ticket("lamp").history[-1].state["drafts"] == 2
    llm = scripted_model()
    llm.chat = lambda messages, **_: type("Reply", (), {"text": "A17"})()  # never a good draft
    graph = build(llm, Payments())
    history = graph.begin(initial("lamp"))
    assert graph.run(history) == "done"
    assert history[-1].state["drafts"] == MAX_DRAFTS


def test_large_refunds_wait_for_a_person():
    waiting = run_ticket("chair")
    assert waiting.status == "paused"
    assert waiting.paid == []
    assert waiting.history[-1].due == ("approve",)
    assert run_ticket("chair", "yes").paid == [("B42", 180)]
    assert run_ticket("chair", "no").paid == []


def test_going_back_and_answering_differently_keeps_the_first_history():
    graph = build(scripted_model(), Payments())
    history = graph.begin(initial("chair"))
    graph.run(history)
    pause = history[-1].step
    yes, no = edit(history, pause, answer="yes"), edit(history, pause, answer="no")
    graph.run(yes)
    graph.run(no)
    assert yes[-1].state["decision"] == "approved"
    assert no[-1].state["decision"] == "rejected"
    assert "answer" not in history[-1].state


def test_a_paused_run_survives_a_restart():
    """The checkpoint is plain data: write it as JSON, forget the program, and go on."""
    first = build(scripted_model(), Payments())
    history = first.begin(initial("chair"))
    first.run(history)
    text = json.dumps(asdict(history[-1]))

    saved = json.loads(text)
    checkpoint = Checkpoint(saved["step"], saved["state"], tuple(saved["due"]))
    payments = Payments()
    later = edit([checkpoint], checkpoint.step, answer="yes")
    assert build(scripted_model(), payments).run(later) == "done"
    assert payments.paid == [("B42", 180)]


def test_after_a_crash_only_the_key_prevents_a_second_refund():
    outcome = {
        (resume, keys): run_with_crash(resume=resume, use_keys=keys)
        for resume in (True, False)
        for keys in (True, False)
    }
    assert {k: len(r.paid) for k, r in outcome.items()} == {
        (True, True): 1,
        (True, False): 2,
        (False, True): 1,
        (False, False): 2,
    }
    assert outcome[True, True].model_calls == 3
    assert outcome[False, True].model_calls == 4


def test_every_transition_is_an_arrow_of_the_diagram():
    arrows = {(a, b) for a, b, _ in EDGES}
    seen = set()
    for frames in export.scenarios().values():
        for frame in frames:
            if frame["event"] == "step":
                for target in frame["due"]:
                    assert any((source, target) in arrows for source in frame["ran"])
                    seen.add(target)
    assert seen == {b for _, b in arrows} - {END}


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    first = read_json(export.LESSON, "runs")
    export.main()
    assert read_json(export.LESSON, "runs") == first
    assert len(first["data"]["runs"] if "data" in first else first["runs"]) == 8


def test_a_late_order_goes_to_a_person(monkeypatch):
    """`decide` reads the notes: a small refund that comes too late is not automatic."""
    monkeypatch.setitem(ORDERS["A17"], "days", 900)
    assert run_ticket("lamp").history[-1].due == ("approve",)
