"""Tests for the neuron lesson: every number the page quotes is checked here."""

from __future__ import annotations

import hashlib

import numpy as np
import pytest
import torch

from lessons.common.export import read_json
from lessons.m02_neural_networks.l01_neuron import export
from lessons.m02_neural_networks.l01_neuron.neuron import (
    ACTIVATIONS,
    GATE_INPUTS,
    GATE_TARGETS,
    collapse,
    decision_line,
    identity,
    neuron,
    relu,
    sigmoid,
    step,
    tanh,
    train_perceptron,
    two_linear_layers,
    xor_network,
)
from lessons.m02_neural_networks.l01_neuron.with_torch import torch_neuron


def test_activations_match_hand_values():
    z = np.array([-2.0, 0.0, 2.0])
    np.testing.assert_array_equal(step(z), [0.0, 1.0, 1.0])
    np.testing.assert_allclose(sigmoid(z), [0.11920292, 0.5, 0.88079708], atol=1e-8)
    np.testing.assert_allclose(tanh(z), [-0.96402758, 0.0, 0.96402758], atol=1e-8)
    np.testing.assert_array_equal(relu(z), [0.0, 0.0, 2.0])
    np.testing.assert_array_equal(identity(z), z)


def test_neuron_worked_example():
    """The example of the Intuition section: x = [2, 3], w = [0.5, -1], b = 1 gives z = -1."""
    x, w, b = np.array([2.0, 3.0]), np.array([0.5, -1.0]), 1.0
    assert neuron(x, w, b, identity) == pytest.approx(-1.0)
    assert neuron(x, w, b, step) == 0.0
    assert neuron(x, w, b, sigmoid) == pytest.approx(0.2689, abs=1e-4)
    assert neuron(x, w, b, tanh) == pytest.approx(-0.7616, abs=1e-4)
    assert neuron(x, w, b, relu) == 0.0


def test_neuron_handles_a_batch():
    X = np.array([[2.0, 3.0], [0.0, 0.0], [4.0, 1.0]])  # (3, 2)
    out = neuron(X, np.array([0.5, -1.0]), 1.0, identity)
    assert out.shape == (3,)
    np.testing.assert_allclose(out, [-1.0, 1.0, 2.0])


def test_decision_line():
    slope, intercept = decision_line(np.array([1.0, 2.0]), -2.0)  # x1 + 2 x2 - 2 = 0
    assert (slope, intercept) == pytest.approx((-0.5, 1.0))
    assert decision_line(np.array([1.0, 0.0]), 0.0) is None


def test_neuron_agrees_with_pytorch():
    rng = np.random.default_rng(0)
    w, b = rng.normal(size=3), 0.3
    X = rng.normal(size=(5, 3))
    ours = neuron(X, w, b, sigmoid)
    theirs = torch_neuron(w, b)(torch.tensor(X, dtype=torch.float32)).detach().numpy()[:, 0]
    np.testing.assert_allclose(ours, theirs, atol=1e-6)


@pytest.mark.parametrize("gate", ["and", "or"])
def test_perceptron_learns_separable_gates(gate):
    y = GATE_TARGETS[gate]
    w, b, history = train_perceptron(GATE_INPUTS, y)
    assert history[-1]["mistakes"] == 0
    np.testing.assert_array_equal(neuron(GATE_INPUTS, w, b, step), y)


def test_perceptron_never_learns_xor():
    _, _, history = train_perceptron(GATE_INPUTS, GATE_TARGETS["xor"], max_epochs=200)
    assert len(history) == 200  # it never had a clean pass, so it never stopped early
    assert all(entry["mistakes"] > 0 for entry in history)


def test_no_single_line_solves_xor():
    """A coarse search over weights: the best any single neuron can do on XOR is 3 out of 4."""
    grid = np.linspace(-3, 3, 25)
    y = GATE_TARGETS["xor"]
    best = 0
    for w1 in grid:
        for w2 in grid:
            for b in grid:
                correct = int((neuron(GATE_INPUTS, np.array([w1, w2]), b, step) == y).sum())
                best = max(best, correct)
    assert best == 3


def test_linear_layers_collapse_into_one():
    rng = np.random.default_rng(1)
    W1, b1 = rng.normal(size=(4, 2)), rng.normal(size=4)
    W2, b2 = rng.normal(size=(3, 4)), rng.normal(size=3)
    X = rng.normal(size=(10, 2))
    W, b = collapse(W1, b1, W2, b2)
    np.testing.assert_allclose(two_linear_layers(X, W1, b1, W2, b2), X @ W.T + b, atol=1e-12)


def test_xor_network_needs_its_activation():
    np.testing.assert_array_equal(xor_network(GATE_INPUTS), GATE_TARGETS["xor"])
    # Without the hidden activation the two hidden neurons cancel: the answer is always 0.
    np.testing.assert_array_equal(xor_network(GATE_INPUTS, identity), [0.0, 0.0, 0.0, 0.0])


def test_every_listed_activation_keeps_the_shape():
    z = np.linspace(-3, 3, 7).reshape(7, 1)
    for name, fn in ACTIVATIONS.items():
        assert fn(z).shape == z.shape, name


def test_export_is_reproducible_and_consistent(tmp_data_dir):
    export.main()
    files = sorted(p for p in (tmp_data_dir / export.LESSON).iterdir())
    assert [p.name for p in files] == [
        "activations.json",
        "gates.json",
        "points.json",
        "xor_network.json",
    ]
    first = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    export.main()
    second = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    assert first == second

    gates = read_json(export.LESSON, "gates")["gates"]
    assert gates["and"]["learned"]
    assert gates["or"]["learned"]
    assert not gates["xor"]["learned"]
    xor = read_json(export.LESSON, "xor_network")
    assert xor["with_step"]["output"] == [0, 1, 1, 0]
    assert xor["without_activation"]["collapsed"] == {"w": [0.0, 0.0], "b": -0.5}
    curves = read_json(export.LESSON, "activations")
    assert len(curves["z"]) == 121
    assert curves["curves"]["sigmoid"][60] == 0.5
