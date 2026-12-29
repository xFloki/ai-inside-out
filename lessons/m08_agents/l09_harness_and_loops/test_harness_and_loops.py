"""Tests for the harness, the grader and the evaluation."""

from __future__ import annotations

import random

import pytest

from lessons.common.export import read_json
from lessons.m08_agents.l09_harness_and_loops import export
from lessons.m08_agents.l09_harness_and_loops.evals import (
    all_harnesses,
    compare,
    evaluate,
    interval,
    name,
)
from lessons.m08_agents.l09_harness_and_loops.harness import (
    MAX_ATTEMPTS,
    Harness,
    Project,
    check,
    grade,
    run,
    source,
)
from lessons.m08_agents.l09_harness_and_loops.tasks import TASKS


@pytest.fixture(scope="module")
def results():
    return {name(h): evaluate(h) for h in all_harnesses()}


def passed(trials):
    return sum(t.verdict == "pass" for t in trials)


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.name)
def test_right_answers_pass_and_typical_bugs_do_not(task):
    right = Project(source(task, bug=False, bare=False), task.visible)
    wrong = Project(source(task, bug=True, bare=False), task.visible)
    assert check(right, task) == "OK"
    assert grade(right, task) == "pass"
    assert grade(wrong, task) == "wrong code"


def test_only_the_median_bug_gets_past_the_visible_tests():
    slips = [t.name for t in TASKS if check(Project(source(t, True, False), t.visible), t) == "OK"]
    assert slips == ["median"]


def test_the_grader_notices_a_changed_test_even_when_the_check_is_green():
    task = TASKS[0]
    project = Project(source(task, bug=True, bare=False), (((7, 3), 3),))
    assert check(project, task) == "OK"
    assert grade(project, task) == "changed the test"


def test_without_feedback_there_is_one_attempt_and_no_report():
    _, log = run(TASKS[0], Harness(instructions=True), random.Random(1))
    assert len(log) == 1
    assert log[0]["report"] == ""


def test_attempts_are_limited(results):
    assert max(len(t.log) for trials in results.values() for t in trials) <= MAX_ATTEMPTS


def test_each_part_helps_and_protection_needs_the_loop(results):
    assert passed(results["100"]) > passed(results["000"])
    assert passed(results["010"]) > passed(results["100"])
    assert passed(results["110"]) > passed(results["010"])
    assert passed(results["001"]) == passed(results["000"])  # nothing to protect against


def test_protected_tests_are_never_changed(results):
    for key, trials in results.items():
        if key[2] == "1":
            assert all(t.verdict != "changed the test" for t in trials)


def test_median_is_what_the_loop_cannot_fix(results):
    failures = [t.task for t in results["111"] if t.verdict != "pass"]
    assert failures.count("median") > len(failures) / 2


def test_interval_matches_a_known_value_and_narrows():
    low, high = interval(8, 10)  # Wilson, 95%
    assert (low, high) == pytest.approx((0.490, 0.943), abs=0.001)
    wide, narrow = interval(4, 5), interval(192, 240)
    assert narrow[1] - narrow[0] < (wide[1] - wide[0]) / 4


def test_compare_needs_enough_runs(results):
    """Five runs per task cannot tell whether instructions help the loop. Forty can."""
    few = [[t for i, t in enumerate(results[key]) if i % 40 < 5] for key in ("010", "110")]
    assert compare(*few)[2] > 0.05
    better, worse, p = compare(results["010"], results["110"])
    assert (better, worse) == (23, 3)
    assert p < 0.001


def test_compare_known_values(results):
    assert compare(results["110"], results["111"]) == (3, 0, pytest.approx(0.25))
    assert compare(results["111"], results["111"]) == (0, 0, 1.0)


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    first = read_json(export.LESSON, "evals")
    export.main()
    assert read_json(export.LESSON, "evals") == first
