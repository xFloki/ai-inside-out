"""Tests for m02_neural_networks/l05_cnn. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
import torch
import torch.nn.functional as F

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l05_cnn import export
from lessons.m02_neural_networks.l05_cnn.conv import (
    HORIZONTAL_EDGE,
    VERTICAL_EDGE,
    conv2d,
    conv2d_fast,
    correlate2d,
    edge_example,
    max_pool2d,
    output_size,
    relu,
)
from lessons.m02_neural_networks.l05_cnn.model import (
    SmallCNN,
    count_parameters,
    forward_numpy,
    to_numpy_weights,
)
from lessons.m02_neural_networks.l05_cnn.transfer import reuse


def test_one_patch_by_hand():
    # Top-left 3x3 patch of the example: columns 0 0 1. The filter's columns are -1 0 1.
    # Products: three cells of 0 * -1, three of 0 * 0, three of 1 * 1 = 3.
    example = edge_example()
    assert example["vertical"][0, 0] == 3.0
    assert np.array_equal(example["vertical"], [[3, 3, 0], [3, 3, 0], [3, 3, 0]])
    assert np.array_equal(example["horizontal"], np.zeros((3, 3)))


def test_a_filter_fires_on_its_own_pattern_only():
    stripes = np.tile([0.0, 0.0, 1.0, 1.0], (6, 2))  # vertical stripes
    assert np.abs(correlate2d(stripes, VERTICAL_EDGE)).max() == 3.0
    assert np.abs(correlate2d(stripes, HORIZONTAL_EDGE)).max() == 0.0
    assert np.abs(correlate2d(stripes.T, HORIZONTAL_EDGE)).max() == 3.0


def test_output_size_formula():
    assert output_size(28, kernel=3) == 26
    assert output_size(28, kernel=3, padding=1) == 28
    assert output_size(28, kernel=2, stride=2) == 14
    assert correlate2d(np.zeros((28, 28)), np.zeros((3, 3))).shape == (26, 26)


@pytest.mark.parametrize("padding", [0, 1])
def test_conv2d_matches_pytorch(padding):
    rng = seed_everything(0)
    x = rng.normal(size=(3, 9, 8))
    weight = rng.normal(size=(4, 3, 3, 3))
    bias = rng.normal(size=4)
    expected = F.conv2d(
        torch.from_numpy(x)[None], torch.from_numpy(weight), torch.from_numpy(bias), padding=padding
    )[0].numpy()
    assert np.allclose(conv2d(x, weight, bias, padding), expected)
    assert np.allclose(conv2d_fast(x, weight, bias, padding), expected)


def test_relu_and_max_pool_match_pytorch():
    rng = seed_everything(1)
    x = rng.normal(size=(2, 6, 6))
    assert np.array_equal(relu(np.array([-2.0, 0.0, 3.0])), [0.0, 0.0, 3.0])
    expected = F.max_pool2d(torch.from_numpy(x)[None], 2)[0].numpy()
    assert np.allclose(max_pool2d(x), expected)
    assert max_pool2d(np.arange(16.0).reshape(1, 4, 4)).tolist() == [[[5.0, 7.0], [13.0, 15.0]]]


def test_model_shapes_and_parameter_count():
    seed_everything(0)
    model = SmallCNN()
    assert model(torch.zeros(5, 1, 28, 28)).shape == (5, 10)
    # conv1: 8 * (1 * 9) + 8 = 80; conv2: 16 * (8 * 9) + 16 = 1,168; linear: 784 * 10 + 10 = 7,850
    assert count_parameters(model) == 80 + 1168 + 7850 == 9098


def test_numpy_forward_matches_pytorch():
    rng = seed_everything(0)
    model = SmallCNN()
    image = rng.uniform(size=(28, 28)).astype(np.float32)
    acts = forward_numpy(to_numpy_weights(model), image)
    assert acts["conv1"].shape == (8, 28, 28)
    assert acts["pool1"].shape == (8, 14, 14)
    assert acts["conv2"].shape == (16, 14, 14)
    assert acts["pool2"].shape == (16, 7, 7)
    with torch.no_grad():
        expected = model(torch.from_numpy(image)[None, None])[0].numpy()
    assert np.allclose(acts["logits"], expected, atol=1e-4)
    assert np.isclose(acts["probs"].sum(), 1.0)


def test_training_learns_to_tell_bars_apart():
    """A tiny version of the training loop: vertical bars are class 0, horizontal bars class 1."""
    rng = seed_everything(0)
    images = np.zeros((64, 1, 28, 28), dtype=np.float32)
    labels = np.arange(64) % 2
    for i, label in enumerate(labels):
        position = rng.integers(4, 24)
        if label == 0:
            images[i, 0, :, position : position + 2] = 1.0
        else:
            images[i, 0, position : position + 2, :] = 1.0
    x, y = torch.from_numpy(images), torch.from_numpy(labels)
    model = SmallCNN()
    optimizer = torch.optim.Adam(model.parameters(), lr=5e-3)
    losses = []
    for _ in range(40):
        loss = F.cross_entropy(model(x), y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        losses.append(loss.item())
    assert losses[-1] < 0.2 * losses[0]
    assert (model(x).argmax(1) == y).float().mean() == 1.0


def test_exported_network_recognizes_the_exported_digits():
    """The committed weights, run with the from-scratch NumPy code, agree with the committed data."""
    weights = read_tensors(export.LESSON, "weights")
    assert sum(w.size for w in weights.values()) == 9098
    samples = read_json(export.LESSON, "samples")
    assert len(samples["examples"]) == 20
    for sample in samples["examples"] + samples["mistakes"]:
        image = np.array(sample["pixels"], dtype=np.float32).reshape(28, 28) / 255.0
        acts = forward_numpy(weights, image)
        assert int(acts["logits"].argmax()) == sample["predicted"]
        assert np.isclose(acts["probs"].max(), sample["confidence"], atol=1e-3)
    assert all(s["predicted"] == s["label"] for s in samples["examples"])
    assert all(s["predicted"] != s["label"] for s in samples["mistakes"])
    by_index = {s["index"]: s for s in samples["examples"]}
    for ref in read_json(export.LESSON, "reference")["samples"]:
        image = np.array(by_index[ref["index"]]["pixels"], dtype=np.float64).reshape(28, 28) / 255.0
        acts = forward_numpy({k: v.astype(np.float64) for k, v in weights.items()}, image)
        assert np.allclose(acts["logits"], ref["logits"])
        assert np.isclose(acts["conv2"].sum(), ref["sums"]["conv2"])


def test_exported_training_log_is_consistent():
    training = read_json(export.LESSON, "training")
    assert training["n_parameters"] == 9098
    assert training["test_accuracy"][-1] > 0.98
    accuracies = [row["accuracy"] for row in training["shift_accuracy"]]
    assert np.isclose(accuracies[0], training["test_accuracy"][-1], atol=1e-4)
    assert accuracies[-1] < accuracies[0]  # far enough off-center, the network fails


@pytest.mark.slow
@pytest.mark.network
def test_export_is_reproducible(tmp_data_dir):
    """Needs MNIST (downloaded once) and, if there is no checkpoint, half a minute of training."""
    export.main()
    files = sorted((tmp_data_dir / export.LESSON).iterdir())
    first = [f.read_bytes() for f in files]
    export.main()
    assert [f.read_bytes() for f in files] == first


def test_reuse_and_nudging_make_up_for_missing_examples():
    """What the page says about the table: twenty images with both come close to 100 from zero."""
    rows = {r["per_digit"]: r for r in read_json(export.LESSON, "transfer")["rows"]}
    for row in rows.values():
        assert row["both"] > row["zero"]
    assert rows[100]["zero"] - rows[20]["both"] < 0.01
    assert abs(rows[20]["random"] - rows[20]["zero"]) < 0.01 < rows[20]["reused"] - rows[20]["zero"]


def test_reusing_a_network_keeps_its_filters_and_frees_the_last_layer():
    trained = SmallCNN()
    model = reuse(trained)
    assert torch.equal(model.conv1.weight, trained.conv1.weight)
    assert not torch.equal(model.fc.weight, trained.fc.weight)
    assert [n for n, p in model.named_parameters() if p.requires_grad] == ["fc.weight", "fc.bias"]
