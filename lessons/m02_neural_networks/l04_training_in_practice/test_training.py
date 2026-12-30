"""Tests for m02_neural_networks/l04_training_in_practice. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m02_neural_networks.l04_training_in_practice import experiments, export
from lessons.m02_neural_networks.l04_training_in_practice.network import (
    backward,
    cross_entropy,
    forward,
    init_mlp,
)
from lessons.m02_neural_networks.l04_training_in_practice.optimizers import (
    OPTIMIZERS,
    SGD,
    Adam,
    Momentum,
    RMSProp,
    cosine_schedule,
)
from lessons.m02_neural_networks.l04_training_in_practice.surfaces import (
    RACERS,
    SURFACES,
    default_lr,
    race,
    regression_data,
    regression_grad,
    steps_to_reach,
)
from lessons.m02_neural_networks.l04_training_in_practice.with_torch import ravine_path


def test_sgd_step_by_hand():
    p = [np.array([1.0, 2.0])]
    SGD(lr=0.1).step(p, [np.array([0.5, -1.0])])
    assert np.allclose(p[0], [0.95, 2.1])  # 1 - 0.1 * 0.5, 2 - 0.1 * -1


def test_momentum_two_steps_by_hand():
    p = [np.array([1.0])]
    optimizer = Momentum(lr=0.1, beta=0.9)
    optimizer.step(p, [np.array([1.0])])  # v = 1,           p = 1 - 0.1 * 1   = 0.9
    optimizer.step(p, [np.array([1.0])])  # v = 0.9 + 1,     p = 0.9 - 0.1 * 1.9 = 0.71
    assert np.allclose(p[0], [0.71])


def test_rmsprop_first_step_by_hand():
    p = [np.array([1.0])]
    RMSProp(lr=0.1, beta=0.99).step(p, [np.array([4.0])])
    # square_avg = 0.01 * 16 = 0.16, its root is 0.4, so the step is 0.1 * 4 / 0.4 = 1.
    assert np.allclose(p[0], [0.0], atol=1e-6)


def test_adam_first_step_has_length_lr_whatever_the_gradient():
    for gradient in (1e-4, 1.0, 1e4):
        p = [np.array([0.0])]
        Adam(lr=0.1).step(p, [np.array([gradient])])
        assert np.isclose(p[0][0], -0.1, rtol=1e-3)


@pytest.mark.parametrize(
    ("name", "lr"), [("sgd", 0.015), ("momentum", 0.015), ("rmsprop", 0.015), ("adam", 0.1)]
)
def test_optimizers_match_pytorch(name, lr):
    surface = SURFACES["ravine"]
    ours = race(surface, name, lr, steps=150)
    assert np.allclose(ours, ravine_path(name, lr, steps=150), rtol=0, atol=1e-10)


def test_cosine_schedule():
    assert cosine_schedule(0, 100, 0.3) == pytest.approx(0.3)
    assert cosine_schedule(50, 100, 0.3) == pytest.approx(0.15)
    assert cosine_schedule(100, 100, 0.3) == pytest.approx(0.0)
    # with a warm-up the learning rate climbs first
    warm = [cosine_schedule(t, 100, 0.3, warmup_steps=10) for t in range(100)]
    assert warm[0] == pytest.approx(0.03)
    assert np.argmax(warm) in (9, 10)


@pytest.mark.parametrize("name", list(SURFACES))
def test_surface_gradients_match_nudges(name):
    surface = SURFACES[name]
    rng = make_rng(0)
    (x0, x1), (y0, y1) = surface.domain
    for _ in range(5):
        p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)])
        eps = 1e-6
        measured = [
            (surface.loss(p + eps * d) - surface.loss(p - eps * d)) / (2 * eps) for d in np.eye(2)
        ]
        assert np.allclose(surface.grad(p), measured, atol=1e-5)
    for minimum in surface.minima:
        assert np.allclose(surface.grad(np.array(minimum)), 0.0, atol=1e-9)


def test_sgd_diverges_past_two_over_the_steepness():
    """On the ravine the steepest curvature is 100, so SGD is stable only below lr = 2 / 100 = 0.02."""
    ravine = SURFACES["ravine"]
    assert ravine.loss(race(ravine, "sgd", 0.0195)[-1]) < 0.02
    assert ravine.loss(race(ravine, "sgd", 0.0205)[-1]) > 1e3
    # The limit comes from the curvature, not from the size of the first gradient.
    near = race(ravine, "sgd", 0.021, start=(-2.0, 0.008))
    assert abs(near[-1][1]) > 1e3
    # Momentum survives a learning rate that makes SGD explode: its limit is 2 * (1 + 0.9) / 100.
    assert ravine.loss(race(ravine, "momentum", 0.035)[-1]) < 1e-3
    assert ravine.loss(race(ravine, "momentum", 0.04)[-1]) > 1e3


def test_race_results_on_the_ravine():
    ravine = SURFACES["ravine"]
    reached = {
        name: steps_to_reach(ravine, race(ravine, name, default_lr(ravine, name)))
        for name in RACERS
    }
    assert reached == {
        "sgd": None,
        "momentum": 79,
        "adam": 69,
    }  # SGD is still on its way at step 150


def test_no_optimizer_wins_everywhere():
    """On a round bowl plain SGD settles first: momentum and Adam overshoot and swing back."""
    bowl = SURFACES["regression_standardized"]
    reached = {
        name: steps_to_reach(bowl, race(bowl, name, default_lr(bowl, name))) for name in RACERS
    }
    assert reached["sgd"] < reached["adam"] < reached["momentum"]
    saddle = SURFACES["saddle"]
    reached = {
        name: steps_to_reach(saddle, race(saddle, name, default_lr(saddle, name)))
        for name in RACERS
    }
    assert reached == {"sgd": 79, "momentum": 53, "adam": 49}


def test_standardizing_the_input_makes_the_line_fit_a_round_bowl():
    raw, standardized = SURFACES["regression"], SURFACES["regression_standardized"]
    # With mean 0 and standard deviation 1, one SGD step with lr = 1 lands on the minimum.
    path = race(standardized, "sgd", 1.0, steps=1)
    assert np.allclose(path[1], standardized.minima[0])
    assert steps_to_reach(raw, race(raw, "sgd", 0.1)) > 3 * steps_to_reach(
        standardized, race(standardized, "sgd", 0.1)
    )


def test_minibatch_gradients_average_to_the_full_gradient():
    x, y = regression_data()
    p = np.array([0.0, 2.0])
    batches = np.arange(64).reshape(16, 4)  # every point exactly once
    mean = np.mean([regression_grad(p, x, y, batch) for batch in batches], axis=0)
    assert np.allclose(mean, regression_grad(p, x, y))
    assert not np.allclose(regression_grad(p, x, y, batches[0]), regression_grad(p, x, y))


def test_network_gradients_match_nudges():
    rng = make_rng(0)
    params = init_mlp([2, 5, 4, 1], rng)
    X, y = rng.normal(size=(8, 2)), rng.integers(0, 2, size=8).astype(float)
    p, activations, masks = forward(params, X)
    grads = backward(params, p, y, activations, masks)
    eps = 1e-6
    for array, grad in zip(params, grads):
        index = tuple(rng.integers(0, s) for s in array.shape)
        original = array[index]
        array[index] = original + eps
        up = cross_entropy(forward(params, X)[0], y)
        array[index] = original - eps
        down = cross_entropy(forward(params, X)[0], y)
        array[index] = original
        assert np.isclose(grad[index], (up - down) / (2 * eps), atol=1e-6)


def test_dropout_drops_in_training_only_and_keeps_the_expected_scale():
    rng = make_rng(0)
    params = init_mlp([2, 2000, 1], rng)
    X = rng.normal(size=(4, 2))
    _, plain, _ = forward(params, X)
    _, dropped, masks = forward(params, X, dropout=0.5, rng=rng)
    assert np.isclose((masks[0] == 0).mean(), 0.5, atol=0.03)  # half the units are silenced
    assert set(np.unique(masks[0])) == {0.0, 2.0}  # and the others are doubled
    assert np.isclose(dropped[1].mean(), plain[1].mean(), rtol=0.1)
    assert np.array_equal(forward(params, X)[0], forward(params, X)[0])  # no dropout: deterministic


def test_initialization_scales():
    runs = {(r["activation"], r["gain"]): r["std"] for r in experiments.initialization()["runs"]}
    assert runs[("tanh", 0.25)][-1] < 0.01  # the signal dies
    assert 0.1 < runs[("tanh", 1.0)][-1] < 0.5  # it survives
    assert runs[("tanh", 4.0)][-1] > 0.7  # many units sit near -1 or 1
    assert runs[("relu", 1.0)][-1] < 0.05 < 0.5 < runs[("relu", 2.0)][-1] < 1.5


def test_too_large_weights_saturate_a_third_of_the_units_and_the_gradient_grows():
    rng = make_rng(0)
    h, weights, hidden = rng.normal(size=(1000, 100)), [], []
    for _ in range(10):
        weights.append(rng.normal(size=(100, 100)) * np.sqrt(4 / 100))
        hidden.append(np.tanh((h if not hidden else hidden[-1]) @ weights[-1]))
    assert 0.25 < (np.abs(hidden[-1]) > 0.9).mean() < 0.4
    d = rng.normal(size=h.shape)
    before = np.linalg.norm(d)
    for W, out in zip(weights[::-1], hidden[::-1], strict=True):
        d = (d * (1 - out**2)) @ W.T
    assert 2 < np.linalg.norm(d) / before < 7


def test_experiments_show_what_the_page_says():
    dropout = {run["dropout"]: run for run in experiments.dropout()["runs"]}
    assert dropout[0.0]["train"][-1] < 0.01  # memorized
    assert dropout[0.5]["val"][-1] < 0.5 * dropout[0.0]["val"][-1]
    normalization = {
        (r["inputs"], r["lr"]): r["loss"][-1] for r in experiments.normalization()["runs"]
    }
    assert normalization[("standardized", 0.1)] < 0.25 < 0.65 < normalization[("raw", 0.1)]
    batch = {
        run["batch_size"]: np.std(run["loss"][-25:]) for run in experiments.batch_size()["runs"]
    }
    assert batch[4] > 5 * batch[256]  # small batches jitter


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    folder = tmp_data_dir / export.LESSON
    first = {f.name: f.read_bytes() for f in sorted(folder.iterdir())}
    export.main()
    assert {f.name: f.read_bytes() for f in sorted(folder.iterdir())} == first
    assert set(first) == {"surfaces.json", "reference_runs.json", "experiments.json"}
    runs = read_json(export.LESSON, "reference_runs")["runs"]
    assert len(runs) == (3 * 2 + 2 * 3) * len(RACERS)
    assert set(OPTIMIZERS) >= {run["optimizer"] for run in runs}
