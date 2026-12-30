"""Tests of everything around the app: the gate, the monitor, the pipeline and the recordings."""

from __future__ import annotations

import re
from contextlib import contextmanager
from pathlib import Path

import pytest

from lessons.m15_ai_engineering.l06_from_laptop_to_production import app, changes, export, gate
from lessons.m15_ai_engineering.l06_from_laptop_to_production.monitor import (
    first_alarm,
    notes,
    recent_share,
)
from lessons.m15_ai_engineering.l06_from_laptop_to_production.traffic import (
    TEMPLATES,
    day,
    fixed_cases,
)
from lessons.m15_ai_engineering.l06_from_laptop_to_production.with_langfuse import traced_route

HERE = Path(__file__).parent


def test_recent_share_by_hand():
    assert recent_share([False, True, True, False], 2) == [None, 0.5, 1.0, 0.5]
    assert first_alarm([False, True, True, False], 2, 0.5) == 3
    assert first_alarm([False] * 50, 20, 0.0) is None


def test_the_gate_needs_enough_right_answers(monkeypatch):
    replies = {case.message: {"queue": case.queue, "order": case.order} for case in fixed_cases()}
    monkeypatch.setattr(gate, "wait_until_up", lambda url: True)
    monkeypatch.setattr(gate, "send", lambda url, message: replies[message])
    assert gate.main("", 32) == 0
    replies[fixed_cases()[0].message] = {"queue": "person", "order": None}
    assert gate.main("", 31) == 0
    assert gate.main("", 32) == 1


def test_cases_and_traffic_are_fixed_and_labeled():
    assert len(fixed_cases()) == sum(map(len, TEMPLATES.values())) == 32
    assert day(240) == day(240)
    for case in fixed_cases() + day(240):
        assert case.queue in app.QUEUES
        assert case.order is None or case.order in case.message


@pytest.mark.parametrize("name", changes.CHANGES)
def test_every_change_really_edits_the_app(tmp_path, name):
    for file in ("app.py", "prompt.txt"):
        (tmp_path / file).write_text((HERE / file).read_text(encoding="utf-8"), encoding="utf-8")
    before = {p.name: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()}
    changes.CHANGES[name](tmp_path)
    assert {p.name: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()} != before


def test_the_page_shows_the_edit_that_was_made():
    assert export.edited("simpler check") == [
        "- if order is not None and str(order) not in message:",
        "+ if str(order) not in message:",
    ]
    assert export.edited("new prompt file")[-1] == "+ a new file: prompt_v2.txt"


def test_each_gate_stops_what_the_page_says():
    stopped = {
        change: next((gate for gate, r in results.items() if not r["passed"]), None)
        for change, results in export.gates()["changes"].items()
    }
    assert stopped == {
        "no change": None,
        "simpler check": "tests",
        "new prompt file": "container",
        "explain first": "answers",
        "shorter prompt": None,
        "smaller model": "answers",
    }


def test_the_recorded_day_is_the_traffic_and_still_checks_the_same():
    seen = notes()
    assert [note["message"] for note in seen] == [case.message for case in day(240)]
    assert [note["model"] for note in seen] == ["qwen3-1.7b"] * 120 + ["qwen3-0.6b"] * 120
    for note in seen:
        assert app.check(note["answer"], note["message"]) == note["problem"]


def test_the_numbers_on_the_page():
    data = export.live()["notes"]
    before, after = data[:120], data[120:]
    assert sum(n["problem"] is not None for n in before) == 0
    assert sum(n["problem"] is not None for n in after) == 29
    assert sum(n["right"] for n in before) == 106
    assert sum(n["right"] for n in after) == 61


def test_the_pipeline_runs_the_same_gates():
    text = (HERE / "ship.yml").read_text(encoding="utf-8")
    steps = (
        "test_app.py",
        "docker build",
        "/health",
        f"gate http://localhost:8000 {changes.NEEDED}",
        "push $",
    )
    assert [text.index(step) for step in steps] == sorted(text.index(step) for step in steps)
    copied = re.search(r"COPY (.*) \./", (HERE / "Dockerfile").read_text(encoding="utf-8"))
    assert copied is not None
    assert all((HERE / name).exists() for name in copied[1].split())


class FakeLangfuse:
    """Remembers what it is told, in place of a Langfuse server."""

    def __init__(self):
        self.seen, self.scores = [], []

    @contextmanager
    def start_as_current_observation(self, **about):
        self.seen.append(about)
        yield self

    def update(self, **more):
        self.seen[-1] = {**self.seen[-1], **more}

    def score_trace(self, **score):
        self.scores.append(score)


def test_a_trace_holds_the_model_call_and_a_score():
    langfuse = FakeLangfuse()
    ask = lambda message: ('{"queue": "shipping", "order": "91827"}', "stand-in")  # noqa: E731
    note = traced_route("Where is my parcel?", langfuse, ask)
    assert note["problem"] == "invented number"
    assert [seen["name"] for seen in langfuse.seen] == ["route", "model"]
    assert langfuse.scores[0]["value"] == 1.0
