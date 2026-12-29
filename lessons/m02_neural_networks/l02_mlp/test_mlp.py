"""Tests for the MLP lesson: shapes, hand-checked gradients, and agreement with PyTorch."""

from __future__ import annotations

import hashlib
import itertools

import numpy as np
import pytest
import torch
from torch import nn

from lessons.common.export import read_json
from lessons.m02_neural_networks.l02_mlp import export
from lessons.m02_neural_networks.l02_mlp.mlp import (
    accuracy,
    backward,
    copy_params,
    count_parameters,
    cross_entropy,
    forward,
    gradient_step,
    grid_points,
    init_mlp,
    neuron_maps,
    predict,
    toy_dataset,
    train,
)
from lessons.m02_neural_networks.l02_mlp.with_torch import load_params, torch_mlp, train_torch


def make(sizes, activation="tanh", seed=0):
    return init_mlp(sizes, np.random.default_rng(seed), activation)


def test_shapes_and_parameter_count():
    params = make([2, 4, 4, 1])
    assert [layer["W"].shape for layer in params] == [(4, 2), (4, 4), (1, 4)]
    assert [layer["b"].shape for layer in params] == [(4,), (4,), (1,)]
    # (2*4 + 4) + (4*4 + 4) + (4*1 + 1) = 12 + 20 + 5
    assert count_parameters(params) == 37
    outputs = forward(params, np.zeros((7, 2)))
    assert [o.shape for o in outputs] == [(7, 2), (7, 4), (7, 4), (7, 1)]


def test_forward_by_hand():
    """A 2-2-1 network with round weights, worked out on paper."""
    params = [
        {"W": np.array([[1.0, 0.0], [0.0, 1.0]]), "b": np.array([0.0, 0.0])},
        {"W": np.array([[1.0, -1.0]]), "b": np.array([0.0])},
    ]
    x = np.array([[1.0, 0.0]])
    # hidden = tanh([1, 0]) = [0.76159, 0]; z = 0.76159; p = sigmoid(0.76159) = 0.68170
    assert predict(params, x)[0] == pytest.approx(0.68170, abs=1e-5)
    # with ReLU: hidden = [1, 0]; p = sigmoid(1) = 0.73106
    assert predict(params, x, "relu")[0] == pytest.approx(0.73106, abs=1e-5)


def test_no_hidden_layer_is_a_single_sigmoid_neuron():
    params = [{"W": np.array([[0.5, -1.0]]), "b": np.array([1.0])}]
    assert predict(params, np.array([[2.0, 3.0]]))[0] == pytest.approx(0.2689, abs=1e-4)


def test_cross_entropy_values():
    assert cross_entropy(np.array([0.5, 0.5]), np.array([1.0, 0.0])) == pytest.approx(np.log(2))
    assert cross_entropy(np.array([0.9]), np.array([1.0])) == pytest.approx(0.10536, abs=1e-5)
    assert np.isfinite(cross_entropy(np.array([0.0, 1.0]), np.array([1.0, 0.0])))


@pytest.mark.parametrize("activation", ["tanh", "relu"])
def test_backward_matches_finite_differences(activation):
    rng = np.random.default_rng(3)
    X, y = rng.normal(size=(12, 2)), (rng.random(12) > 0.5).astype(float)
    params = make([2, 5, 3, 1], activation, seed=3)
    grads = backward(params, forward(params, X, activation), y, activation)
    eps = 1e-6
    for layer, grad in zip(params, grads):
        for key in ("W", "b"):
            index = tuple(0 for _ in layer[key].shape)  # check one entry of each array
            original = layer[key][index]
            layer[key][index] = original + eps
            up = cross_entropy(predict(params, X, activation), y)
            layer[key][index] = original - eps
            down = cross_entropy(predict(params, X, activation), y)
            layer[key][index] = original
            assert grad[key][index] == pytest.approx((up - down) / (2 * eps), abs=1e-7)


def test_backward_agrees_with_pytorch_autograd():
    rng = np.random.default_rng(4)
    X, y = rng.normal(size=(20, 2)), (rng.random(20) > 0.5).astype(float)
    params = make([2, 4, 4, 1], seed=4)
    ours = backward(params, forward(params, X), y)

    model = load_params(torch_mlp([2, 4, 4, 1]).double(), params)
    loss = nn.BCEWithLogitsLoss()(model(torch.from_numpy(X))[:, 0], torch.from_numpy(y))
    loss.backward()
    assert loss.item() == pytest.approx(cross_entropy(predict(params, X), y), abs=1e-10)
    linears = [m for m in model if isinstance(m, nn.Linear)]
    for grad, linear in zip(ours, linears):
        np.testing.assert_allclose(grad["W"], linear.weight.grad.numpy(), rtol=0, atol=1e-10)
        np.testing.assert_allclose(grad["b"], linear.bias.grad.numpy(), rtol=0, atol=1e-10)


def test_training_matches_pytorch_step_for_step():
    X, y = toy_dataset("moons")
    params = make([2, 4, 4, 1], seed=1)
    model = load_params(torch_mlp([2, 4, 4, 1]).double(), params)
    ours = train(params, X, y, lr=0.3, steps=50)[-1]
    theirs = train_torch(model, torch.from_numpy(X), torch.from_numpy(y), lr=0.3, steps=50)
    assert ours == pytest.approx(theirs, abs=1e-9)


def test_loss_goes_down_and_moons_are_solved():
    X, y = toy_dataset("moons")
    params = make([2, 4, 4, 1])
    losses = train(params, X, y, lr=0.3, steps=1500)
    assert losses[-1] < 0.1 < losses[0]
    assert all(later < earlier for earlier, later in itertools.pairwise(losses))  # no spikes
    assert accuracy(params, X, y) > 0.97


def test_one_neuron_cannot_solve_circles_but_three_hidden_neurons_can():
    X, y = toy_dataset("circles")
    single = make([2, 1])
    train(single, X, y, lr=0.3, steps=1500)
    assert accuracy(single, X, y) < 0.7
    hidden = make([2, 3, 1])
    train(hidden, X, y, lr=0.3, steps=1500)
    assert accuracy(hidden, X, y) > 0.97


def test_zero_initialization_never_breaks_the_symmetry():
    """Pitfall from the lesson: neurons that start identical stay identical forever."""
    X, y = toy_dataset("circles")
    params = [
        {"W": np.zeros((3, 2)), "b": np.zeros(3)},
        {"W": np.zeros((1, 3)), "b": np.zeros(1)},
    ]
    train(params, X, y, lr=0.3, steps=500)
    assert np.allclose(params[0]["W"], params[0]["W"][0])  # all three rows are the same neuron
    assert accuracy(params, X, y) < 0.7


def test_gradient_step_returns_loss_before_the_update():
    X, y = toy_dataset("xor")
    params = make([2, 4, 1])
    before = cross_entropy(predict(params, X), y)
    assert gradient_step(copy_params(params), X, y, lr=1.0) == pytest.approx(before)


def test_neuron_maps_layout():
    params = make([2, 3, 1])
    hidden, output = neuron_maps(params, n=8)
    assert hidden.shape == (3, 8, 8)
    assert output.shape == (1, 8, 8)
    grid = grid_points(8)
    assert grid[0, 1] > grid[-1, 1]  # first row is the top of the picture
    assert grid[0, 0] < grid[7, 0]  # and runs left to right
    np.testing.assert_allclose(output[0].ravel(), predict(params, grid))


def test_export_is_reproducible_and_consistent(tmp_data_dir):
    export.main()
    files = sorted((tmp_data_dir / export.LESSON).iterdir())
    assert [p.name for p in files] == [
        "circle_features.json",
        "datasets.json",
        "reference_runs.json",
        "width_vs_depth.json",
    ]
    first = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    export.main()
    assert first == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

    # Replaying a run from the exported starting weights reproduces the exported losses.
    run = read_json(export.LESSON, "reference_runs")["runs"]["moons"]
    data = read_json(export.LESSON, "datasets")["datasets"]["moons"]
    X, y = np.array(data["x"]), np.array(data["y"], dtype=float)
    params = [{"W": np.array(layer["W"]), "b": np.array(layer["b"])} for layer in run["init"]]
    losses = train(params, X, y, lr=run["lr"], steps=300)
    np.testing.assert_allclose(
        [losses[s] for s in run["check"]["steps"]], run["check"]["loss"], rtol=1e-12
    )

    # The numbers quoted in the lesson's Intuition section.
    features = read_json(export.LESSON, "circle_features")
    assert features["accuracy"] == pytest.approx(0.99)
    assert features["probes"]["inside"]["p"] < 0.01
    assert features["probes"]["outside"]["p"] > 0.95
    assert np.sign(features["probes"]["inside"]["hidden"]).tolist() == [-1.0, -1.0, 1.0]
    assert np.sign(features["probes"]["outside"]["hidden"]).tolist() == [-1.0, 1.0, 1.0]

    # "How wide, how deep": at the same 105 parameters, the deeper network solves the spiral.
    narrow, wide, deep = read_json(export.LESSON, "width_vs_depth")["runs"]
    assert [run["n_parameters"] for run in (narrow, wide, deep)] == [33, 105, 105]
    assert narrow["accuracy"] < wide["accuracy"] < deep["accuracy"] == 1.0


@pytest.mark.parametrize(
    ("start", "lr", "loss"),
    [(0.5, 0.3, 0.287), (0.0, 0.3, 0.693), (None, 0.03, 0.284)],
    ids=["equal weights", "zero weights", "small learning rate"],
)
def test_pitfalls_on_the_page(start, lr, loss):
    """The failed moons runs whose final losses the page quotes."""
    X, y = toy_dataset("moons")
    params = init_mlp([2, 4, 4, 1], np.random.default_rng(0))
    if start is not None:
        for layer in params:
            layer["W"][:] = start
    assert train(params, X, y, lr=lr, steps=1500)[-1] == pytest.approx(loss, abs=1e-3)
