"""Tests for m15_ai_engineering/l03_changing_without_breaking. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

from collections import Counter

import pytest

from lessons.common.seeds import seed_everything
from lessons.m15_ai_engineering.l03_changing_without_breaking import export
from lessons.m15_ai_engineering.l03_changing_without_breaking.cases import (
    CASES,
    FRESH,
    KINDS,
    QUEUES,
    Case,
)
from lessons.m15_ai_engineering.l03_changing_without_breaking.checks import failure, failures
from lessons.m15_ai_engineering.l03_changing_without_breaking.compare import (
    MUST_PASS,
    chance_of_luck,
    compare,
    gate,
    load_answers,
    main,
    right_per_kind,
)
from lessons.m15_ai_engineering.l03_changing_without_breaking.prompts import VERSIONS
from lessons.m15_ai_engineering.l03_changing_without_breaking.record import RUNS, is_current
from lessons.m15_ai_engineering.l03_changing_without_breaking.release import (
    messages_to_notice,
    release,
)

WITH_NUMBER = Case("Where is order 12345?", "shipping", "12345", "order")
WITHOUT = Case("Where is it?", "shipping", None, "none")


@pytest.fixture(scope="module")
def named() -> dict[str, list[str | None]]:
    return {
        name: failures(FRESH if name.startswith("fresh") else CASES, run["answers"])
        for name, run in load_answers().items()
    }


def test_cases_are_consistent():
    assert len(CASES) == 100
    assert len({case.text for case in CASES + FRESH}) == len(CASES) + len(FRESH)
    assert set(MUST_PASS) <= {case.text for case in CASES}
    for case in CASES + FRESH:
        assert case.queue in QUEUES
        assert case.kind in KINDS
        assert case.order is None or case.order in case.text


def test_no_prompt_shows_a_test_case():
    for prompt in VERSIONS.values():
        assert not any(case.text in prompt for case in CASES + FRESH)


@pytest.mark.parametrize(
    ("case", "answer", "name"),
    [
        (WITH_NUMBER, '{"queue": "shipping", "order": "12345"}', None),
        (WITH_NUMBER, '{"queue": "billing", "order": "12345"}', "wrong queue"),
        (WITH_NUMBER, '{"queue": "shipping", "order": null}', "missed number"),
        (WITH_NUMBER, '{"queue": "shipping", "order": "54321"}', "wrong number"),
        (WITHOUT, '{"queue": "shipping", "order": "12345"}', "invented number"),
        (WITHOUT, '{"queue": "shipping", "order": null"}', "unreadable"),
        (WITHOUT, '{"queue": "delivery", "order": null}', "unreadable"),
        (WITHOUT, '{"queue": "shipping"}', "unreadable"),
        (WITHOUT, "null", "unreadable"),
        (WITHOUT, '{"queue": "shipping", "order": "null"}', "unreadable"),  # the word, not null
    ],
)
def test_every_failure_has_a_name(case, answer, name):
    assert failure(case, answer) == name


def test_compare_by_hand():
    before = [None, "wrong queue", None, "missed number"]
    after = [None, None, "unreadable", "unreadable"]
    assert compare(before, after) == ["still right", "fixed", "broken", "still wrong"]


def test_chance_of_luck_by_hand():
    assert chance_of_luck(3, 0) == pytest.approx(2 / 8)  # HHH or TTT
    assert chance_of_luck(1, 1) == 1.0
    assert chance_of_luck(0, 0) == 1.0


def test_gate_stops_a_better_average_that_loses_one_kind(named):
    before, after = named["v1"], named["v2"]
    assert after.count(None) > before.count(None)
    assert gate(CASES, before, after) == ["'other' fell from 17 to 13"]


def test_gate_rules_one_by_one():
    cases = CASES
    fine: list[str | None] = [None] * len(cases)
    assert gate(cases, fine, fine) == []
    slip = list(fine)
    slip[0] = "wrong queue"  # order 48213 is a must-pass case
    assert gate(cases, fine, slip) == [
        "total fell from 100 to 99",
        "must pass: 'I was charged twice for order 48213.' (wrong queue)",
    ]


def test_the_highest_total_is_not_the_one_that_passes(named):
    right = {v: named[v].count(None) for v in VERSIONS}
    assert max(right, key=right.get) == "v3"
    assert gate(CASES, named["v1"], named["v3"])
    assert gate(CASES, named["v1"], named["v4"]) == []


def test_command_line_exit_codes(capsys):
    assert main("v1", "v2") == 1
    assert "STOP" in capsys.readouterr().out
    assert main("v1", "v4") == 0
    assert "RELEASE" in capsys.readouterr().out


def test_an_edited_prompt_needs_new_answers(monkeypatch, capsys):
    monkeypatch.setitem(VERSIONS, "v4", "Always answer with the word banana.")
    assert not is_current("v4", load_answers())
    assert main("v1", "v4") == 1
    assert "no answers for its present text" in capsys.readouterr().out


def test_claims_about_invented_numbers(named):
    invented = [named[v].count("invented number") for v in ("v1", "v2", "v3", "v4")]
    assert invented == [0, 3, 6, 3]


def test_recording_is_complete():
    runs = load_answers()
    assert set(runs) == set(RUNS)
    assert all(is_current(name, runs) for name in RUNS)
    for name, run in runs.items():
        assert len(run["answers"]) == len(FRESH if name.startswith("fresh") else CASES)


def test_unreadable_answers_of_v2_are_one_stray_quote(named):
    runs = load_answers()
    broken = [
        (case, answer)
        for case, answer, name in zip(CASES, runs["v2"]["answers"], named["v2"], strict=True)
        if name == "unreadable"
    ]
    assert len(broken) == 8
    assert {answer for _, answer in broken} == {'{"queue": "technical", "order": null"}'}


def test_messages_to_notice():
    # 0.92 multiplied by itself 36 times is the first product under 5%.
    assert messages_to_notice(0.08) == 36
    assert 0.92**36 < 0.05 < 0.92**35


def test_a_smaller_share_costs_fewer_bad_answers_and_more_time():
    releases = [release(share, 0.08) for share in (0.01, 0.1, 1.0)]
    assert releases == sorted(releases, key=lambda r: r.bad_answers)
    assert releases == sorted(releases, key=lambda r: -r.hours_to_be_sure)


def test_bad_answers_match_a_simulation():
    rng = seed_everything(0)
    per_hour = 10  # 5% of 200 messages
    first = rng.geometric(0.08, size=20_000)  # the message that brings the first failure
    later = rng.binomial(per_hour, 0.08, size=20_000)  # failures in the hour it takes to go back
    r = release(0.05, 0.08)
    assert (1 + later).mean() == pytest.approx(r.bad_answers, rel=0.02)
    assert first.mean() / per_hour == pytest.approx(r.hours_to_first, rel=0.03)


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    files = sorted((tmp_data_dir / export.LESSON).glob("*.json"))
    first = [file.read_bytes() for file in files]
    export.main()
    assert [file.read_bytes() for file in files] == first
    assert [file.name for file in files] == ["release.json", "versions.json"]


def test_exported_totals(named):
    data = export.build_versions()
    for name, run in data["runs"].items():
        assert run["right"] == right_per_kind(CASES, named[name])
    changes = data["pairs"]["v1>v2"]["changes"]
    assert changes == Counter(compare(named["v1"], named["v2"]))
    assert changes["fixed"] - changes["broken"] == 6
