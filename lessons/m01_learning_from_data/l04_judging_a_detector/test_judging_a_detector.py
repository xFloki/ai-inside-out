"""Offline tests: the counts and prices on tiny cases, and what the page says about the export."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m01_learning_from_data.l04_judging_a_detector.evaluate import calibrate
from lessons.m01_learning_from_data.l04_judging_a_detector.export import LESSON
from lessons.m01_learning_from_data.l04_judging_a_detector.judge import (
    Counts,
    at_rarity,
    average_miss,
    break_even,
    cheapest_threshold,
    cost,
    count,
    for_new_rarity,
)
from lessons.m01_learning_from_data.l04_judging_a_detector.messages import Part, count_digits, split

P = np.array([0.9, 0.6, 0.2, 0.7, 0.1, 0.3])
BAD = np.array([1, 1, 1, 0, 0, 0])


def test_the_four_counts():
    counts = count(P, BAD, 0.5)
    assert counts == Counts(caught=2, missed=1, false_alarms=1, left_alone=2)
    assert (counts.recall, counts.precision, counts.accuracy) == pytest.approx(
        (2 / 3, 2 / 3, 2 / 3)
    )


def test_no_alarms_means_no_precision():
    assert np.isnan(count(P, BAD, 1.0).precision)


def test_the_small_example_of_the_page():
    counts = Counts(9, 1, 20, 970)
    assert counts.accuracy == pytest.approx(0.979)
    assert counts.precision == pytest.approx(9 / 29)
    assert cost(counts, 1, 10) == 201


def test_rarity_changes_precision_and_not_recall():
    counts = count(P, BAD, 0.5)
    common, rare = at_rarity(counts, 0.5), at_rarity(counts, 0.01)
    assert common.recall == pytest.approx(rare.recall)
    assert common.precision == pytest.approx(counts.precision)
    assert rare.precision < 0.03
    assert rare.caught + rare.missed + rare.false_alarms + rare.left_alone == pytest.approx(1000)


def test_the_cheapest_threshold_follows_the_prices():
    dear_misses = cheapest_threshold(P, BAD, 0.5, price_missed=100, price_false_alarm=1)
    dear_alarms = cheapest_threshold(P, BAD, 0.5, price_missed=1, price_false_alarm=100)
    assert dear_misses == 0.1  # catches all three
    assert dear_alarms == 0.7  # disturbs nobody


def test_metrics_match_sklearn():
    metrics = pytest.importorskip("sklearn.metrics")
    rng = make_rng(0)
    bad = (rng.random(500) < 0.2).astype(int)
    p = np.clip(0.3 * bad + 0.6 * rng.random(500), 0, 1)
    counts, alarms = count(p, bad, 0.5), p > 0.5
    assert counts.recall == pytest.approx(metrics.recall_score(bad, alarms))
    assert counts.precision == pytest.approx(metrics.precision_score(bad, alarms))


def test_break_even_is_where_both_choices_cost_the_same():
    p = break_even(price_missed=1, price_false_alarm=10)
    assert p * 1 == pytest.approx((1 - p) * 10)
    assert p == pytest.approx(10 / 11)


def test_correcting_for_a_new_rarity_keeps_probabilities_honest():
    """Draw cases whose true p is known at 50% and check it against Bayes' rule at 5%."""
    x = np.linspace(-3, 3, 7)
    bad, fine = np.exp(-((x - 1) ** 2) / 2), np.exp(-((x + 1) ** 2) / 2)
    before = bad * 0.5 / (bad * 0.5 + fine * 0.5)
    now = bad * 0.05 / (bad * 0.05 + fine * 0.95)
    assert for_new_rarity(before, 0.5, 0.05) == pytest.approx(now)


def test_calibration_repairs_a_timid_model():
    pytest.importorskip("sklearn")
    rng = make_rng(0)
    truth = rng.normal(size=20_000) * 3  # the logit it should give
    bad = (rng.random(truth.size) < 1 / (1 + np.exp(-truth))).astype(int)
    timid = 1 / (1 + np.exp(-truth / 2))
    honest = calibrate(timid, bad)(timid)
    assert np.abs(honest - 1 / (1 + np.exp(-truth))).max() < 0.03


def test_average_miss():
    assert average_miss([11, 22, 39], [10, 20, 30]) == pytest.approx(4)


def test_the_split_shares_nothing():
    messages = Part([str(i) for i in range(40)], np.arange(40) % 2)
    parts = split(messages)
    assert [len(part.texts) for part in parts] == [20, 10, 10]
    assert sorted(t for part in parts for t in part.texts) == sorted(messages.texts)


def test_digits_are_counted():
    assert count_digits(["call 0800 now", "see you"]).tolist() == [4, 0]


def test_what_the_page_says_about_the_choices():
    choices = read_json(LESSON, "choices")
    rows = {row["share"]: row for row in choices["rows"]}
    common, rare = rows[0.12], rows[0.001]
    assert common["paid"] < common["rule"] < common["nothing"]
    assert choices["honesty"]["spam"] > 0.9 > choices["honesty"]["said"]
    for row in rows.values():
        assert row["calibrated"] < row["rule"]
    assert rare["promised"] < rare["rule"] < rare["nothing"] < rare["paid"]
    assert rare["rule_beats_nothing"] == rare["splits"] > rare["paid_beats_nothing"]
