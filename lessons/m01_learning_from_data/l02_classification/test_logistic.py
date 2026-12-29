"""Tests for the from-scratch logistic regression. All run offline in well under a second."""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pytest

from lessons.common.data import toy_2d
from lessons.common.export import read_json
from lessons.m01_learning_from_data.l02_classification import export
from lessons.m01_learning_from_data.l02_classification.logistic import (
    accuracy,
    boundary_points,
    cross_entropy,
    cross_entropy_from_logits,
    gradients,
    logits,
    predict_proba,
    sigmoid,
    train,
)
from lessons.m01_learning_from_data.l02_classification.with_sklearn import fit_with_sklearn


def test_sigmoid_known_values():
    assert sigmoid(np.array(0.0)) == pytest.approx(0.5)
    assert sigmoid(np.array(1.5)) == pytest.approx(0.8176, abs=1e-4)
    z = np.linspace(-6, 6, 13)
    assert np.allclose(sigmoid(z) + sigmoid(-z), 1.0)  # symmetric around 0.5
    assert np.all(np.diff(sigmoid(z)) > 0)  # always increasing


def test_cross_entropy_by_hand():
    # A coin-flip prediction costs log(2) whatever the label is.
    assert cross_entropy(np.array([0.5, 0.5]), np.array([0, 1])) == pytest.approx(np.log(2))
    # p = 0.9 for a true 1 costs -log(0.9); for a true 0 it costs -log(0.1).
    assert cross_entropy(np.array([0.9]), np.array([1])) == pytest.approx(0.10536, abs=1e-5)
    assert cross_entropy(np.array([0.9]), np.array([0])) == pytest.approx(2.30259, abs=1e-5)


def test_cross_entropy_is_finite_for_certain_wrong_answers():
    assert np.isfinite(cross_entropy(np.array([0.0, 1.0]), np.array([1, 0])))


def test_loss_from_logits_matches_loss_from_probabilities():
    rng = np.random.default_rng(0)
    z = rng.normal(scale=3, size=50)
    y = rng.integers(0, 2, size=50)
    assert cross_entropy_from_logits(z, y) == pytest.approx(cross_entropy(sigmoid(z), y))
    # ...and it stays finite where the naive formula would need clipping.
    assert cross_entropy_from_logits(np.array([800.0]), np.array([0])) == pytest.approx(800.0)


def test_gradient_matches_finite_differences():
    X, y = toy_2d("moons", n=40, seed=1)
    w, b, eps = np.array([0.3, -0.7]), 0.2, 1e-6
    grad_w, grad_b = gradients(X, y, predict_proba(X, w, b))

    def loss(w, b):
        return cross_entropy_from_logits(logits(X, w, b), y)

    for i in range(2):
        step = np.zeros(2)
        step[i] = eps
        numeric = (loss(w + step, b) - loss(w - step, b)) / (2 * eps)
        assert grad_w[i] == pytest.approx(numeric, abs=1e-6)
    numeric_b = (loss(w, b + eps) - loss(w, b - eps)) / (2 * eps)
    assert grad_b == pytest.approx(numeric_b, abs=1e-6)


def test_training_starts_at_log2_and_the_loss_goes_down():
    X, y = toy_2d("blobs", n=120, seed=0)
    w, b, history = train(X, y, lr=1.0, steps=200)
    losses = [s.loss for s in history]
    assert len(history) == 201
    assert losses[0] == pytest.approx(np.log(2))  # w = 0 predicts 0.5 for everything
    assert all(later < earlier for earlier, later in pairwise(losses))
    assert history[-1].accuracy > 0.95
    assert accuracy(predict_proba(X, w, b), y) == history[-1].accuracy


def test_a_straight_line_cannot_separate_circles():
    X, y = toy_2d("circles", n=120, seed=0)
    _, _, history = train(X, y, lr=1.0, steps=200)
    assert history[-1].accuracy < 0.7


def test_agrees_with_scikit_learn():
    X, y = toy_2d("moons", n=120, seed=0)
    w, b, _ = train(X, y, lr=2.0, steps=3000)
    w_lib, b_lib = fit_with_sklearn(X, y)
    assert np.allclose(w, w_lib, atol=0.05)
    assert b == pytest.approx(b_lib, abs=0.05)


def test_boundary_points_lie_on_the_boundary():
    w, b = np.array([2.0, -1.0]), 0.5
    for point in boundary_points(w, b):
        assert np.dot(w, point) + b == pytest.approx(0.0)
    steep = np.array([3.0, 0.1])  # nearly vertical line: solved for the horizontal coordinate
    for point in boundary_points(steep, b):
        assert np.dot(steep, point) + b == pytest.approx(0.0)
    assert boundary_points(np.zeros(2), 0.0) is None


def test_export_writes_reproducible_files(tmp_data_dir):
    export.main()
    first = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    export.main()
    second = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    assert first == second
    assert set(first) == {"datasets.json", "runs.json", "worked_example.json"}

    runs = read_json(export.LESSON, "runs")
    assert set(runs) == set(export.DATASETS)
    run = runs["blobs"]["1"]
    assert len(run["loss"]) == export.STEPS + 1
    assert run["loss"][-1] < run["loss"][0]

    example = read_json(export.LESSON, "worked_example")
    first_point = example["points"][0]
    assert first_point["z"] == pytest.approx(1.5)  # 2*1 - 1*1 + 0.5
    assert first_point["p"] == pytest.approx(0.8176, abs=1e-4)
