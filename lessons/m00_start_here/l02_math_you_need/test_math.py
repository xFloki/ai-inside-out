"""Tests for the math tour: every function is checked against a value you can compute by hand."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.m00_start_here.l02_math_you_need import export
from lessons.m00_start_here.l02_math_you_need.derivatives import (
    bowl,
    curve,
    curve_derivative,
    numerical_derivative,
    numerical_gradient,
    secant_slope,
)
from lessons.m00_start_here.l02_math_you_need.matrices import (
    PRESETS,
    apply,
    apply_to_points,
    determinant,
    rotation,
    scaling,
    shear,
)
from lessons.m00_start_here.l02_math_you_need.probability import (
    LOGITS,
    expected_value,
    frequencies,
    sample,
    softmax,
    surprise,
)
from lessons.m00_start_here.l02_math_you_need.vectors import (
    angle_degrees,
    cosine_similarity,
    dot,
    dot_by_hand,
    norm,
    project,
)

# ------------------------------------------------------------------------- vectors


def test_dot_product_by_hand_and_with_numpy():
    a, b = np.array([3.0, 1.0]), np.array([2.0, 2.0])
    assert dot_by_hand(a, b) == 8.0  # 3*2 + 1*2
    assert dot(a, b) == 8.0
    assert dot(np.array([1.0, 0.0]), np.array([0.0, 1.0])) == 0.0  # right angle


def test_matrix_product_worked_out_on_the_page():
    a, b = np.array([[1, 2, 0], [0, 1, 3]]), np.array([[2, 1], [0, 1], [1, 0]])
    assert (a @ b).tolist() == [[2, 3], [3, 1]]
    by_dots = [[dot(row, column) for column in b.T] for row in a]
    assert by_dots == [[2, 3], [3, 1]]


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


# ------------------------------------------------------------------------ matrices


def test_columns_are_where_the_basis_vectors_land():
    M = np.array([[2.0, -1.0], [1.0, 3.0]])
    assert np.allclose(apply(M, np.array([1.0, 0.0])), M[:, 0])
    assert np.allclose(apply(M, np.array([0.0, 1.0])), M[:, 1])
    v = np.array([1.0, 2.0])
    assert np.allclose(apply(M, v), M @ v)
    assert np.allclose(apply(M, v), [0.0, 7.0])  # 1*(2,1) + 2*(-1,3)


def test_apply_to_points_matches_one_at_a_time():
    M = shear(1.0)
    points = np.array([[0.0, 0.0], [1.0, 2.0], [-1.0, 0.5]])
    expected = np.array([apply(M, p) for p in points])
    assert np.allclose(apply_to_points(M, points), expected)


def test_determinant_is_the_area_scale():
    assert determinant(scaling(2.0, 3.0)) == pytest.approx(6.0)
    assert determinant(rotation(33.0)) == pytest.approx(1.0)
    assert determinant(shear(5.0)) == pytest.approx(1.0)
    assert determinant(PRESETS["flip"][0]) == pytest.approx(-1.0)
    assert determinant(PRESETS["squash"][0]) == pytest.approx(0.0)
    for M, _ in PRESETS.values():
        assert determinant(M) == pytest.approx(np.linalg.det(M))


def test_rotation_keeps_lengths_and_composition_order_matters():
    v = np.array([3.0, 4.0])
    assert norm(apply(rotation(70.0), v)) == pytest.approx(5.0)
    assert np.allclose(apply(rotation(90.0), np.array([1.0, 0.0])), [0.0, 1.0])
    A, B = rotation(90.0), scaling(2.0, 1.0)
    assert np.allclose(apply(B @ A, v), apply(B, apply(A, v)))  # B @ A means "A first"
    assert not np.allclose(B @ A, A @ B)


# --------------------------------------------------------------------- derivatives


def test_secant_slopes_approach_the_exact_derivative():
    exact = curve_derivative(1.0)
    assert exact == 2.0
    assert secant_slope(curve, 1.0, 1.0) == pytest.approx(3.0)  # (4 - 1) / 1
    assert secant_slope(curve, 1.0, 0.1) == pytest.approx(2.1)  # (1.21 - 1) / 0.1
    errors = [abs(secant_slope(curve, 1.0, h) - exact) for h in (1.0, 0.1, 0.01, 0.001)]
    assert errors == sorted(errors, reverse=True)
    assert numerical_derivative(curve, 1.0) == pytest.approx(exact, abs=1e-6)


def test_slope_sign_says_which_way_is_downhill():
    assert numerical_derivative(curve, 0.0) == pytest.approx(0.0, abs=1e-6)  # the bottom
    assert numerical_derivative(curve, -2.0) < 0 < numerical_derivative(curve, 2.0)


def test_gradient_points_uphill_and_vanishes_at_the_bottom():
    assert np.allclose(numerical_gradient(bowl, np.array([3.0, 0.0])), [4.0, 8.0], atol=1e-6)
    assert np.allclose(numerical_gradient(bowl, np.array([1.0, -2.0])), [0.0, 0.0], atol=1e-6)
    point = np.array([3.0, 0.0])
    downhill = point - 0.1 * numerical_gradient(bowl, point)
    assert bowl(downhill) < bowl(point)


# --------------------------------------------------------------------- probability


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


def test_expected_value_and_surprise():
    assert expected_value(np.arange(1, 7), np.full(6, 1 / 6)) == pytest.approx(3.5)
    assert surprise(1.0) == 0.0
    assert surprise(0.5) == pytest.approx(np.log(2))
    assert surprise(0.01) > surprise(0.5)


# -------------------------------------------------------------------------- export


def test_export_writes_reproducible_files(tmp_data_dir):
    export.main()
    first = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    export.main()
    second = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    assert first == second
    assert set(first) == {"playground.json", "derivative.json", "distribution.json"}

    playground = read_json(export.LESSON, "playground")
    assert playground["vectors"]["dot"] == 6.0  # (3, 1) · (1, 3)
    assert [p["id"] for p in playground["presets"]] == list(PRESETS)

    distribution = read_json(export.LESSON, "distribution")
    assert sum(distribution["probs"]) == pytest.approx(1.0, abs=1e-5)
    assert len(distribution["frequencies"]) == len(export.DRAW_COUNTS)


def test_libraries_agree_with_the_from_scratch_versions():
    from lessons.m00_start_here.l02_math_you_need.with_libraries import (
        derivatives_in_pytorch,
        linear_algebra_in_numpy,
    )

    a, b = np.array([3.0, 1.0]), np.array([1.0, 3.0])
    results = linear_algebra_in_numpy()
    assert np.isclose(results["dot"], dot_by_hand(a, b))
    assert np.isclose(results["cosine"], cosine_similarity(a, b))
    assert np.allclose(results["transformed"], apply(shear(1.0), np.array([1.0, 2.0])))
    assert np.allclose(results["probs"], softmax(LOGITS))

    slope, gradient = derivatives_in_pytorch()
    assert np.isclose(slope, numerical_derivative(curve, 1.0))
    assert np.allclose(gradient, numerical_gradient(bowl, np.array([3.0, 0.0])), atol=1e-4)
