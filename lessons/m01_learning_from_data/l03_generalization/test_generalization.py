"""Tests for polynomial fitting, model selection and the bias-variance split. Offline, a few seconds."""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.m01_learning_from_data.l03_generalization import export
from lessons.m01_learning_from_data.l03_generalization.bias_variance import (
    GRID,
    bias_variance,
    replay_training_sets,
)
from lessons.m01_learning_from_data.l03_generalization.polyfit import (
    MAX_DEGREE,
    N_PER_SPLIT,
    NOISE,
    design_matrix,
    fit_ridge,
    make_split,
    mse,
    predict,
    select_model,
    true_function,
    validation_curve,
)
from lessons.m01_learning_from_data.l03_generalization.with_sklearn import fit_with_sklearn


def test_design_matrix_by_hand():
    Phi = design_matrix(np.array([2.0, -1.0]), degree=3)
    assert Phi.tolist() == [[1, 2, 4, 8], [1, -1, 1, -1]]
    # weights [1, 0, 3] mean 1 + 3x²
    assert predict(np.array([2.0]), np.array([1.0, 0.0, 3.0])) == pytest.approx(13.0)


def test_split_has_three_disjoint_parts():
    split = make_split()
    parts = [split.x_train, split.x_val, split.x_test]
    assert [len(p) for p in parts] == [N_PER_SPLIT] * 3
    assert len(np.unique(np.concatenate(parts))) == 3 * N_PER_SPLIT


def test_least_squares_recovers_an_exact_polynomial():
    x = np.linspace(-1, 1, 9)
    y = 2.0 - x + 0.5 * x**3
    assert np.allclose(fit_ridge(x, y, degree=3), [2.0, -1.0, 0.0, 0.5])


def test_degree_zero_predicts_the_mean():
    split = make_split()
    assert fit_ridge(split.x_train, split.y_train, degree=0) == pytest.approx(split.y_train.mean())


def test_a_polynomial_with_one_weight_per_point_passes_through_every_point():
    split = make_split()
    w = fit_ridge(split.x_train, split.y_train, degree=N_PER_SPLIT - 1)
    assert mse(split.x_train, split.y_train, w) < 1e-9
    assert mse(split.x_val, split.y_val, w) > 100  # ...and is useless on new points


def test_train_error_never_rises_with_degree_but_validation_error_does():
    train_errors, val_errors = validation_curve(make_split())
    assert all(later <= earlier + 1e-9 for earlier, later in pairwise(train_errors))
    best = int(np.argmin(val_errors))
    assert 2 < best < 8
    assert val_errors[MAX_DEGREE] > 100 * val_errors[best]


def test_ridge_matches_the_normal_equations():
    split = make_split()
    degree, lam = 5, 0.1
    Phi = design_matrix(split.x_train, degree)
    penalty = lam * np.eye(degree + 1)
    penalty[0, 0] = 0.0  # the bias weight is free
    expected = np.linalg.solve(Phi.T @ Phi + penalty, Phi.T @ split.y_train)
    assert np.allclose(fit_ridge(split.x_train, split.y_train, degree, lam), expected)


def test_ridge_shrinks_the_weights_and_rescues_the_validation_error():
    split = make_split()
    free = fit_ridge(split.x_train, split.y_train, MAX_DEGREE, lam=0.0)
    tamed = fit_ridge(split.x_train, split.y_train, MAX_DEGREE, lam=1e-3)
    assert np.abs(tamed).max() < 1e-3 * np.abs(free).max()
    assert mse(split.x_val, split.y_val, tamed) < 0.1 < mse(split.x_val, split.y_val, free)
    # Far too much penalty flattens the curve: both errors go back up (underfitting).
    flat = fit_ridge(split.x_train, split.y_train, MAX_DEGREE, lam=100.0)
    assert mse(split.x_train, split.y_train, flat) > 5 * mse(split.x_train, split.y_train, tamed)


def test_agrees_with_scikit_learn():
    split = make_split()
    for degree, lam in [(3, 0.01), (9, 1e-3), (14, 1.0)]:
        ours = fit_ridge(split.x_train, split.y_train, degree, lam)
        theirs = fit_with_sklearn(split.x_train, split.y_train, degree, lam)
        assert np.allclose(ours, theirs, atol=1e-6)


def test_selected_model_is_scored_on_test_only_once_and_validation_is_optimistic():
    split = make_split()
    best = select_model(split, export.LAMS)
    assert best["val_error"] == min(
        mse(split.x_val, split.y_val, fit_ridge(split.x_train, split.y_train, d, lam))
        for d in range(MAX_DEGREE + 1)
        for lam in export.LAMS
    )
    assert best["test_error"] > best["val_error"]  # true for this dataset, and typical
    assert best["test_error"] > NOISE**2 * 0.5  # no model can beat the noise by much


def test_bias_falls_and_variance_rises_with_degree():
    x_train = make_split().x_train
    y_replays = replay_training_sets(x_train)
    simple = bias_variance(x_train, y_replays, degree=1)
    medium = bias_variance(x_train, y_replays, degree=4)
    wild = bias_variance(x_train, y_replays, degree=MAX_DEGREE)
    assert simple["bias_sq"] > medium["bias_sq"] > wild["bias_sq"]
    assert simple["variance"] < medium["variance"] < wild["variance"]
    assert medium["expected_error"] < simple["expected_error"] < wild["expected_error"]
    # Regularisation trades a little bias for a lot less variance.
    tamed = bias_variance(x_train, y_replays, degree=MAX_DEGREE, lam=1e-3)
    assert tamed["variance"] < 1e-3 * wild["variance"]
    assert tamed["bias_sq"] > wild["bias_sq"]


def test_average_of_replayed_fits_approaches_the_noise_free_fit():
    x_train = make_split().x_train
    y_replays = replay_training_sets(x_train, count=4000, seed=3)
    degree = 3
    Phi = design_matrix(GRID, degree)
    monte_carlo = np.mean([Phi @ fit_ridge(x_train, y, degree) for y in y_replays], axis=0)
    exact = Phi @ fit_ridge(x_train, true_function(x_train), degree)
    assert np.allclose(monte_carlo, exact, atol=0.02)


def test_expected_error_matches_fresh_test_points():
    """bias² + variance + noise predicts the average error on new data."""
    x_train = make_split().x_train
    y_replays = replay_training_sets(x_train, count=400, seed=5)
    degree = 4
    parts = bias_variance(x_train, y_replays, degree)
    rng = np.random.default_rng(7)
    errors = []
    for y in y_replays:
        w = fit_ridge(x_train, y, degree)
        y_new = true_function(GRID) + rng.normal(scale=NOISE, size=len(GRID))
        errors.append(mse(GRID, y_new, w))
    assert np.mean(errors) == pytest.approx(parts["expected_error"], rel=0.05)


def test_export_writes_reproducible_files(tmp_data_dir):
    export.main()
    first = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    export.main()
    second = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    assert first == second
    assert set(first) == {"dataset.json", "fits.json", "bias_variance.json"}

    fits = read_json(export.LESSON, "fits")
    assert len(fits["weights"]) == len(export.LAMS)
    assert [len(w) for w in fits["weights"][0]] == [d + 1 for d in export.DEGREES]

    # The rounded weights still draw the same curve as the full-precision ones.
    split = make_split()
    for lam_index, degree in [(0, MAX_DEGREE), (4, 9)]:
        exported = np.array(fits["weights"][lam_index][degree])
        exact = fit_ridge(split.x_train, split.y_train, degree, export.LAMS[lam_index])
        assert np.allclose(predict(GRID, exported), predict(GRID, exact), atol=1e-4)

    selected = fits["selected"]
    assert fits["val_mse"][selected["lam_index"]][selected["degree"]] == pytest.approx(
        selected["val_mse"]
    )
    replays = read_json(export.LESSON, "bias_variance")["replays"]
    assert len(replays["y"]) == export.N_SHOWN_REPLAYS
    assert len(replays["weights"]) == export.N_SHOWN_REPLAYS
