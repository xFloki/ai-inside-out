"""Tests for the backpropagation lesson: hand-computed gradients, nudges, and PyTorch."""

from __future__ import annotations

import hashlib
import math

import numpy as np
import pytest
import torch

from lessons.common.export import read_json
from lessons.m02_neural_networks.l03_backprop import export
from lessons.m02_neural_networks.l03_backprop.engine import (
    Value,
    numerical_gradient,
    topological_order,
)
from lessons.m02_neural_networks.l03_backprop.graph import (
    chain_example,
    descend,
    neuron_example,
    reuse_example,
    trace,
)
from lessons.m02_neural_networks.l03_backprop.tensor import (
    Tensor,
    init_mlp,
    mlp_loss,
    moons,
    train,
    unbroadcast,
)
from lessons.m02_neural_networks.l03_backprop.with_torch import neuron_gradients

# ------------------------------------------------------------------ scalar engine


def test_chain_example_by_hand():
    """L = (w*x - y)² at w=2, x=3, y=10: prediction 6, error -4, loss 16, dL/dw = 2*(-4)*3."""
    loss = chain_example()
    loss.backward()
    grads = {v.label: v.grad for v in topological_order(loss) if not v.parents}
    assert loss.data == 16.0
    assert grads == {"w": -24.0, "x": -16.0, "y": 8.0}


def test_a_value_used_twice_adds_its_gradients():
    """L = (x + y) * x at x=3, y=2: dL/dx = (x + y) + x = 8 arrives along two paths."""
    out = reuse_example()
    out.backward()
    grads = {v.label: v.grad for v in topological_order(out) if not v.parents}
    assert out.data == 15.0
    assert grads == {"x": 8.0, "y": 3.0}


def test_neuron_example_numbers_quoted_in_the_lesson():
    loss = neuron_example()
    loss.backward()
    nodes = {v.label: v for v in topological_order(loss) if v.label}
    assert nodes["z"].data == pytest.approx(-1.0)
    assert nodes["a"].data == pytest.approx(-0.7616, abs=1e-4)
    assert loss.data == pytest.approx(3.1032, abs=1e-4)
    assert nodes["a"].grad == pytest.approx(-3.5232, abs=1e-4)
    assert nodes["z"].grad == pytest.approx(-1.4796, abs=1e-4)
    assert nodes["w1"].grad == pytest.approx(-2.9593, abs=1e-4)
    assert nodes["w2"].grad == pytest.approx(-4.4389, abs=1e-4)
    assert nodes["b"].grad == pytest.approx(-1.4796, abs=1e-4)


def test_neuron_example_agrees_with_pytorch():
    loss = neuron_example()
    loss.backward()
    ours = {v.label: v.grad for v in topological_order(loss) if v.label}
    theirs = neuron_gradients()
    assert loss.data == pytest.approx(theirs["loss"], abs=1e-12)
    for name in ("w1", "w2", "b"):
        assert ours[name] == pytest.approx(theirs[name], abs=1e-12)


def test_every_operation_against_a_nudge():
    def f(a, b, c):
        a, b, c = (v if isinstance(v, Value) else Value(v) for v in (a, b, c))
        h = (a * b - c / a + 2.0) ** 3
        return (
            h.tanh() + (a * 0.5).sigmoid() + (b - 1.0).relu() + (-c).exp() + (a + 3.0).log()
        ) / b

    inputs = [1.3, 2.1, -0.7]
    values = [Value(x) for x in inputs]
    out = f(*values)
    out.backward()
    measured = numerical_gradient(lambda *xs: f(*xs).data, inputs)
    assert [v.grad for v in values] == pytest.approx(measured, abs=1e-6)


def test_reflected_operators_and_constants():
    x = Value(4.0)
    out = 1.0 - 2.0 * x + 8.0 / x  # 1 - 8 + 2 = -5; d/dx = -2 - 8/16 = -2.5
    out.backward()
    assert out.data == -5.0
    assert x.grad == -2.5


def test_backward_twice_does_not_double_the_gradients():
    loss = neuron_example()
    loss.backward()
    first = [v.grad for v in topological_order(loss)]
    loss.backward()
    assert [v.grad for v in topological_order(loss)] == first


def test_topological_order_puts_parents_first():
    loss = neuron_example()
    order = topological_order(loss)
    position = {id(v): i for i, v in enumerate(order)}
    assert order[-1] is loss
    assert len(order) == 13  # 6 inputs + 7 operations
    for node in order:
        assert all(position[id(p)] < position[id(node)] for p in node.parents)


def test_power_needs_a_constant_exponent():
    with pytest.raises(TypeError):
        Value(2.0) ** Value(3.0)


# ----------------------------------------------------------------------- tracing


def test_trace_replays_the_backward_pass_exactly():
    graph = trace(neuron_example())
    nodes = graph["nodes"]
    assert len(graph["forward_steps"]) == 7
    assert len(graph["backward_steps"]) == 7
    assert sum(len(step["pushes"]) for step in graph["backward_steps"]) == 12
    assert graph["backward_steps"][0]["node"] == graph["root"]
    # The last total written for every node is its final gradient.
    final = {}
    for step in graph["backward_steps"]:
        for push in step["pushes"]:
            assert push["contribution"] == push["local"] * push["upstream"]
            final[push["to"]] = push["total"]
    for node_id, total in final.items():
        assert total == nodes[node_id]["grad"]


def test_trace_shows_the_two_paths_into_a_reused_value():
    graph = trace(reuse_example())
    x_id = next(n["id"] for n in graph["nodes"] if n["label"] == "x")
    into_x = [p for step in graph["backward_steps"] for p in step["pushes"] if p["to"] == x_id]
    assert [p["contribution"] for p in into_x] == [5.0, 3.0]
    assert [p["total"] for p in into_x] == [5.0, 8.0]


def test_one_descent_step_lowers_the_loss():
    step = descend("neuron", lr=0.1)
    assert step["loss_before"] == pytest.approx(3.1032, abs=1e-4)
    assert step["loss_after"] == pytest.approx(0.0441, abs=1e-4)
    assert step["params"]["w1"] == pytest.approx(0.7959, abs=1e-4)
    # Too large a step overshoots the minimum and lands higher than it started.
    assert descend("chain", lr=0.01)["loss_after"] < 16.0
    assert descend("chain", lr=0.12)["loss_after"] > 16.0


# ------------------------------------------------------------------ tensor engine


def test_unbroadcast():
    g = np.ones((5, 4))
    assert unbroadcast(g, (4,)).tolist() == [5.0] * 4
    assert unbroadcast(g, (5, 1)).tolist() == [[4.0]] * 5
    assert unbroadcast(g, (5, 4)) is g


def test_tensor_operations_agree_with_pytorch():
    rng = np.random.default_rng(0)
    a, b, c = rng.normal(size=(5, 3)), rng.normal(size=(4, 3)), rng.normal(size=(4,))

    A, B, C = Tensor(a), Tensor(b), Tensor(c)
    h = A @ B.T + C  # (5, 4), with the bias broadcast over the batch
    out = (h.tanh() * h.sigmoid() - h.relu() + h.softplus()).mean() + (A * A).sum()
    out.backward()

    ta, tb, tc = (torch.tensor(v, requires_grad=True) for v in (a, b, c))
    th = ta @ tb.T + tc
    tout = (
        torch.tanh(th) * torch.sigmoid(th) - torch.relu(th) + torch.nn.functional.softplus(th)
    ).mean() + (ta * ta).sum()
    tout.backward()

    assert float(out.data) == pytest.approx(tout.item(), abs=1e-12)
    np.testing.assert_allclose(A.grad, ta.grad.numpy(), atol=1e-12)
    np.testing.assert_allclose(B.grad, tb.grad.numpy(), atol=1e-12)
    np.testing.assert_allclose(C.grad, tc.grad.numpy(), atol=1e-12)


def test_mlp_gradients_agree_with_pytorch():
    X, y = moons()
    layers = init_mlp([2, 4, 4, 1], np.random.default_rng(1))
    loss = mlp_loss(layers, Tensor(X), Tensor(y.reshape(-1, 1)))
    loss.backward()

    params = [
        (torch.tensor(W.data, requires_grad=True), torch.tensor(b.data, requires_grad=True))
        for W, b in layers
    ]
    h = torch.tensor(X)
    for i, (W, b) in enumerate(params):
        h = h @ W.T + b
        if i < len(params) - 1:
            h = torch.tanh(h)
    tloss = torch.nn.functional.binary_cross_entropy_with_logits(h[:, 0], torch.tensor(y))
    tloss.backward()

    assert float(loss.data) == pytest.approx(tloss.item(), abs=1e-12)
    for (W, b), (tW, tb) in zip(layers, params):
        np.testing.assert_allclose(W.grad, tW.grad.numpy(), atol=1e-12)
        np.testing.assert_allclose(b.grad, tb.grad.numpy(), atol=1e-12)


def test_autograd_trains_a_network():
    X, y = moons()
    layers = init_mlp([2, 4, 4, 1], np.random.default_rng(0))
    losses = train(layers, X, y, lr=0.3, steps=1500)
    # The two numbers the page and the README quote.
    assert losses[0] == pytest.approx(0.758, abs=5e-4)
    assert losses[-1] == pytest.approx(0.040, abs=5e-4)


def test_softplus_form_is_the_cross_entropy():
    z, y = 0.8, 1.0
    p = 1 / (1 + math.exp(-z))
    direct = -(y * math.log(p) + (1 - y) * math.log(1 - p))
    stable = float((Tensor(z).softplus() - Tensor(y) * Tensor(z)).data)
    assert stable == pytest.approx(direct, abs=1e-12)


# ------------------------------------------------------------------------ export


def test_export_is_reproducible_and_consistent(tmp_data_dir):
    export.main()
    files = sorted((tmp_data_dir / export.LESSON).iterdir())
    assert [p.name for p in files] == ["graphs.json"]
    first = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    export.main()
    assert first == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

    data = read_json(export.LESSON, "graphs")
    assert data["order"] == ["chain", "reuse", "neuron"]
    neuron = data["graphs"]["neuron"]
    assert neuron["inputs"] == {"x1": 2.0, "w1": 0.5, "x2": 3.0, "w2": -1.0, "b": 1.0, "y": 1.0}
    assert neuron["nodes"][neuron["root"]]["label"] == "L"
    assert neuron["update"]["loss_after"] < neuron["update"]["loss_before"]
    labels = [n["label"] for n in neuron["nodes"] if n["parents"]]
    assert labels == ["p1", "p2", "s", "z", "a", "e", "L"]
