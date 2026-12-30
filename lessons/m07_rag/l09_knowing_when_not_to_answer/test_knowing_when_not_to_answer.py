"""Offline tests: the arithmetic on tiny cases, the questions, and what the page says."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.m07_rag.l09_knowing_when_not_to_answer.answer_or_pass import (
    Outcome,
    answer_above,
    curve,
    ranking_quality,
)
from lessons.m07_rag.l09_knowing_when_not_to_answer.corpus import load_documents, load_questions
from lessons.m07_rag.l09_knowing_when_not_to_answer.evaluate import (
    arrays,
    cheapest,
    load_items,
)
from lessons.m07_rag.l09_knowing_when_not_to_answer.export import LESSON

SCORE = np.array([0.9, 0.8, 0.7, 0.6, -np.inf])
RIGHT = np.array([True, False, True, True, False])


def test_coverage_counts_all_questions_and_errors_only_the_answers():
    outcome = Outcome(right=6, wrong=2, passed=2)
    assert outcome.coverage == pytest.approx(0.8)
    assert outcome.error_rate == pytest.approx(0.25)
    assert outcome.bill(price_wrong=10, price_passed=1) == 22


def test_a_declined_answer_never_gets_through():
    assert answer_above(-np.inf, SCORE, RIGHT) == Outcome(right=3, wrong=1, passed=1)


def test_the_curve_adds_one_answer_at_a_time():
    outcomes = curve(SCORE, RIGHT)
    assert [o.right + o.wrong for o in outcomes] == [1, 2, 3, 4]
    assert [o.wrong for o in outcomes] == [0, 1, 1, 1]


def test_the_cheapest_threshold_stops_before_an_expensive_mistake():
    # One right answer saves 1. The next one is wrong and costs 10 instead of 1.
    assert answer_above(cheapest(SCORE, RIGHT), SCORE, RIGHT) == Outcome(1, 0, 4)
    assert cheapest(SCORE, np.zeros(5, bool)) == np.inf


def test_a_score_that_knows_nothing_is_a_coin():
    assert ranking_quality(np.ones(4), np.array([True, False, True, False])) == 0.5
    assert ranking_quality(SCORE, RIGHT) == pytest.approx(1 / 3)


def test_the_curve_matches_sklearn():
    pytest.importorskip("sklearn")
    from lessons.m07_rag.l09_knowing_when_not_to_answer.with_libraries import errors_and_coverage

    score, is_right = arrays(load_items(), "check")
    ours = curve(score, is_right)
    errors, coverage = errors_and_coverage(score, is_right)
    assert [o.error_rate for o in ours][::-1] == pytest.approx(errors.tolist())
    assert [o.coverage for o in ours][::-1] == pytest.approx(coverage.tolist())


def test_every_reference_answer_is_in_the_handbook():
    pages = {d.id: d.text for d in load_documents()}
    questions = load_questions()
    assert len({q.id for q in questions}) == 120
    assert sum(q.answer is None for q in questions) == 40
    assert all(q.evidence in pages[q.doc] for q in questions if q.answer is not None)


def test_a_question_without_an_answer_is_never_marked_right():
    for item in load_items():
        if item.question.answer is None:
            assert "right" not in item.verdict.values(), item.question.id


def test_what_the_page_says():
    results = read_json(LESSON, "results")
    must, may = results["ways"]["must_answer"], results["ways"]["may_decline"]
    assert (must["right"], must["wrong"], must["passed"]) == (66, 25, 29)
    assert (may["right"], may["wrong"], may["passed"]) == (57, 7, 56)
    assert must["bill"] > may["bill"] > 100  # both cost more than passing everything on
    paid = {name: row["paid"] for name, row in results["scores"].items()}
    assert paid["check"] < 100 < min(paid["similarity"], paid["token"])
    items = load_items()
    found = [item.verdict["must_answer"] for item in items if item.found]
    assert (found.count("right"), len(found)) == (65, 66)
