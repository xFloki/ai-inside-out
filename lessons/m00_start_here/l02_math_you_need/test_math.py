"""Tests for the math tour: every function is checked against a value you can compute by hand."""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.m00_start_here.l02_math_you_need import export
from lessons.m00_start_here.l02_math_you_need.probability import (
    LOGITS,
    frequencies,
    sample,
    softmax,
)
from lessons.m00_start_here.l02_math_you_need.slopes import slope, step_down, valley, walk
from lessons.m00_start_here.l02_math_you_need.vectors import (
    angle_degrees,
    cosine_similarity,
    dot,
    dot_by_hand,
    norm,
    project,
)


def test_dot_product_by_hand_and_with_numpy():
    a, b = np.array([3.0, 1.0]), np.array([2.0, 2.0])
    assert dot_by_hand(a, b) == 8.0  # 3*2 + 1*2
    assert dot(a, b) == 8.0
    assert dot(np.array([1.0, 0.0]), np.array([0.0, 1.0])) == 0.0  # right angle


def test_the_characters_on_the_page():
    knight, wizard, giant = np.array([3.0, 1.0]), np.array([1.0, 3.0]), np.array([9.0, 3.0])
    assert dot(knight, wizard) == 6.0
    assert dot(knight, knight) == 10.0
    assert dot(wizard, giant) == 18.0  # larger than knight with knight, only because it is long
    assert cosine_similarity(knight, giant) == pytest.approx(1.0)
    assert cosine_similarity(wizard, giant) == pytest.approx(0.6)
    assert cosine_similarity(knight, wizard) == pytest.approx(0.6)
    potion = np.array([[2.0, 0.0], [0.0, 1.0]])
    assert (potion @ knight).tolist() == [6.0, 1.0]


def test_norm_is_pythagoras():
    assert norm(np.array([3.0, 4.0])) == pytest.approx(5.0)


def test_cosine_similarity_ignores_length():
    a, b = np.array([3.0, 1.0]), np.array([2.0, 2.0])
    assert cosine_similarity(a, b) == pytest.approx(cosine_similarity(10 * a, 0.1 * b))
    assert cosine_similarity(a, a) == pytest.approx(1.0)
    assert cosine_similarity(a, -a) == pytest.approx(-1.0)
    assert angle_degrees(np.array([1.0, 0.0]), np.array([1.0, 1.0])) == pytest.approx(45.0)
    assert angle_degrees(a, a) == pytest.approx(0.0, abs=1e-4)  # the guard handles rounding


def test_projection_leaves_a_perpendicular_remainder():
    a, b = np.array([3.0, 1.0]), np.array([2.0, 2.0])
    shadow = project(a, b)
    assert np.allclose(shadow, [2.0, 2.0])
    assert dot(a - shadow, b) == pytest.approx(0.0)


def test_slope_sign_says_which_way_is_down():
    assert slope(valley, 0.0) == pytest.approx(0.0)  # the bottom
    assert slope(valley, -2.0) == pytest.approx(-4.0)
    assert slope(valley, 2.5) == pytest.approx(5.0)
    assert step_down(valley, 2.5) == pytest.approx(2.0)
    assert step_down(valley, -2.0) == pytest.approx(-1.6)


def test_the_walk_goes_down_with_shorter_and_shorter_steps():
    places = walk(valley, 2.5, 10)
    heights = [valley(x) for x in places]
    assert heights == sorted(heights, reverse=True)
    steps = [a - b for a, b in pairwise(places)]
    assert steps == sorted(steps, reverse=True)


def test_a_step_that_is_too_long_ends_higher():
    assert valley(step_down(valley, 2.0, step_size=1.1)) > valley(2.0)


def test_softmax_is_a_distribution():
    probs = softmax(LOGITS)
    assert probs.sum() == pytest.approx(1.0)
    assert np.all(probs > 0)
    assert np.argmax(probs) == np.argmax(LOGITS)
    assert np.allclose(softmax(np.zeros(4)), 0.25)
    assert np.allclose(softmax(LOGITS + 100.0), probs)  # only differences between logits matter
    assert np.allclose(softmax(np.array([0.0, np.log(3.0)])), [0.25, 0.75])
    assert np.all(np.isfinite(softmax(np.array([1000.0, 0.0]))))


def test_sampled_frequencies_approach_the_probabilities():
    probs = softmax(LOGITS)
    draws = sample(np.random.default_rng(0), probs, 10_000)
    few = np.abs(frequencies(draws[:10], 4) - probs).max()
    many = np.abs(frequencies(draws, 4) - probs).max()
    assert many < 0.02 < few


def test_export_writes_reproducible_files(tmp_data_dir):
    export.main()
    first = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    export.main()
    second = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    assert first == second
    assert set(first) == {"vectors.json", "slope.json", "distribution.json"}
    assert read_json(export.LESSON, "vectors")["dot"] == 6.0  # (3, 1) · (1, 3)
    distribution = read_json(export.LESSON, "distribution")
    assert sum(distribution["probs"]) == pytest.approx(1.0, abs=1e-5)
    assert len(distribution["frequencies"]) == len(export.DRAW_COUNTS)
