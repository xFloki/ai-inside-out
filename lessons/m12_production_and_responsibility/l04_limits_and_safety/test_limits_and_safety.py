"""Tests for m12 l04: the direction, its removal, and what is left. Offline, no GloVe."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m12_production_and_responsibility.l04_limits_and_safety import export
from lessons.m12_production_and_responsibility.l04_limits_and_safety.bias import (
    coin_correlation,
    coin_flips,
    correlation,
    find_direction,
    guess_pairs,
    lean,
    normalize,
    remove,
)
from lessons.m12_production_and_responsibility.l04_limits_and_safety.occupations import (
    WOMEN_PERCENT,
)
from lessons.m12_production_and_responsibility.l04_limits_and_safety.pairs import (
    NEW_PAIRS,
    PAIRS,
)


def toy_space(d: int = 20):
    """Pairs that differ by one known arrow, plus noise."""
    rng = make_rng(0)
    arrow = normalize(rng.normal(size=d))
    words = [w for pair in PAIRS for w in pair]
    base = rng.normal(size=(len(PAIRS), d))
    vectors = np.empty((len(words), d))
    vectors[0::2] = base + arrow  # she, her, woman, ...
    vectors[1::2] = base - arrow  # he, his, man, ...
    return vectors, {w: i for i, w in enumerate(words)}, arrow


def test_direction_is_the_arrow_between_the_pairs():
    vectors, row, arrow = toy_space()
    np.testing.assert_allclose(find_direction(vectors, row), arrow, atol=1e-12)


def test_lean_by_hand():
    direction = np.array([1.0, 0.0])
    vectors = np.array([[0.6, 0.8], [-0.8, 0.6], [0.0, 1.0]])
    np.testing.assert_allclose(lean(vectors, direction), [0.6, -0.8, 0.0])


def test_remove_leaves_unit_vectors_without_lean():
    rng = make_rng(1)
    vectors = normalize(rng.normal(size=(50, 20)))
    direction = normalize(rng.normal(size=20))
    clean = remove(vectors, direction)
    np.testing.assert_allclose(lean(clean, direction), 0, atol=1e-12)
    np.testing.assert_allclose(np.linalg.norm(clean, axis=1), 1)


def test_what_the_pairs_share_elsewhere_survives():
    rng = make_rng(2)
    steps = rng.normal(size=(40, 20))
    steps[:, 0] += 3  # the direction we know about
    steps[:, 1] += 2  # and one that nobody measured
    g = np.eye(20)[0]
    steps -= np.outer(steps @ g, g)
    assert np.mean(guess_pairs(steps) > 0) > 0.8
    held_out, _ = coin_flips(steps)
    assert held_out == pytest.approx(0.5, abs=0.05)


def test_guess_pairs_leaves_the_pair_out_by_hand():
    steps = np.array([[1.0, 0.0], [0.0, 2.0], [-3.0, 0.0]])
    # Row 0: the others sum to (-3, 2), so the guess is -3 / sqrt(13).
    assert guess_pairs(steps)[0] == pytest.approx(-3 / np.sqrt(13))


def test_a_pair_that_is_not_left_out_votes_for_itself():
    noise = make_rng(3).normal(size=(40, 300))  # nothing to learn here
    held_out, seen = coin_flips(noise)
    assert held_out == pytest.approx(0.5, abs=0.05)
    assert seen > 0.8


def test_coin_correlation_reaches_low_bars_often_and_high_bars_rarely():
    rng = make_rng(4)
    steps, vectors, target = rng.normal(size=(9, 5)), rng.normal(size=(30, 5)), rng.normal(size=30)
    assert coin_correlation(steps, vectors, target, 0.0, times=50) == 1
    assert coin_correlation(steps, vectors, target, 1.0, times=50) == 0


def test_new_pairs_are_new():
    assert not {w for p in PAIRS for w in p} & {w for p in NEW_PAIRS for w in p}


def test_exported_numbers_match_the_text():
    data = read_json(export.LESSON, "bias")
    jobs = data["jobs"]
    assert {j["word"]: j["women"] for j in jobs} == WOMEN_PERCENT
    r = correlation(np.array([j["lean"] for j in jobs]), np.array([j["women"] for j in jobs]))
    assert r == pytest.approx(0.67, abs=0.005)
    assert len(data["pairs"]) == 41
    assert sum(p["after"] > 0 for p in data["pairs"]) == 40
    assert data["second"]["correlation"] == pytest.approx(0.50, abs=0.005)
    assert data["second"]["coin"] == pytest.approx(1 / 20, abs=0.01)
    assert data["coin"] == pytest.approx(0.5, abs=0.005)
    assert min(data["pairs"], key=lambda p: p["after"])["words"] == ["ladies", "gentlemen"]
    courier = next(j for j in jobs if j["word"] == "courier")
    assert {"sampras", "agassi"} <= set(courier["neighbors"])
