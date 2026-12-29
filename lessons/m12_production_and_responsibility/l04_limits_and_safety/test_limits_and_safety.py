"""Tests for m12 l04: the direction, its removal, and what is left. Offline, no GloVe."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m12_production_and_responsibility.l04_limits_and_safety import export
from lessons.m12_production_and_responsibility.l04_limits_and_safety.bias import (
    PAIRS,
    accuracy,
    correlation,
    find_direction,
    guess_side,
    lean,
    normalize,
    pick_extremes,
    remove,
)
from lessons.m12_production_and_responsibility.l04_limits_and_safety.occupations import (
    WOMEN_PERCENT,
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


def test_a_habit_spread_over_other_directions_survives():
    rng = make_rng(2)
    side = np.repeat([1, 0], 100)
    vectors = rng.normal(size=(200, 20))
    vectors[:, 0] += np.where(side == 1, 3, -3)  # the direction we know about
    vectors[:, 1] += np.where(side == 1, 1.5, -1.5)  # and one nobody measured
    clean = remove(normalize(vectors), np.eye(20)[0])
    assert accuracy(guess_side(clean, side), side) > 0.85
    shuffled = rng.permutation(side)
    assert accuracy(guess_side(clean, shuffled), shuffled) < 0.65


def test_pick_extremes_skips_what_it_should():
    words = ["aaa", "bbb", "ccc", "ddd", "x1", "eee"]
    rows, side = pick_extremes(words, np.array([5, 4, 3, -3, 9, -5.0]), skip={"aaa"}, n=1)
    assert [words[i] for i in rows] == ["bbb", "eee"]
    assert side.tolist() == [1, 0]


def test_histogram_counts_every_word_once():
    scores, side = np.array([-1.0, -0.2, 0.3, 1.0]), np.array([0, 1, 1, 1])
    h = export.histogram(scores, side)
    assert sum(h["she"]) == 3
    assert sum(h["he"]) == 1
    assert h["accuracy"] == 0.75


def test_exported_numbers_match_the_text():
    data = read_json(export.LESSON, "bias")
    jobs = data["jobs"]
    assert {j["word"]: j["women"] for j in jobs} == WOMEN_PERCENT
    r = correlation(np.array([j["lean"] for j in jobs]), np.array([j["women"] for j in jobs]))
    assert r == pytest.approx(0.67, abs=0.005)
    assert data["leftover"]["before"]["accuracy"] == 1.0
    assert data["leftover"]["after"]["accuracy"] == pytest.approx(0.84, abs=0.005)
    courier = next(j for j in jobs if j["word"] == "courier")
    assert {"sampras", "agassi"} <= set(courier["neighbors"])
