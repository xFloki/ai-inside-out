"""Tests a learner could check by hand or against PyTorch."""

from __future__ import annotations

import numpy as np
import pytest
import torch
import torch.nn.functional as F

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m04_transformer.l01_attention_intuition.attention import (
    attention,
    hard_lookup,
    softmax,
    toy_example,
)
from lessons.m04_transformer.l01_attention_intuition.export import LESSON, export_toy


def test_softmax_rows_sum_to_one_and_keep_order():
    x = np.array([[1.0, 2.0, 3.0], [1000.0, 1000.0, 1000.0]])  # the second row would overflow exp()
    p = softmax(x)
    assert np.allclose(p.sum(axis=-1), 1.0)
    assert p[0, 0] < p[0, 1] < p[0, 2]
    assert np.allclose(p[1], 1 / 3)


def test_toy_example_matches_hand_computation():
    toy = toy_example()
    # q·k for query [1, 1]: animal 4, street 0, cross -2, because -4. Divide by sqrt(2).
    assert np.allclose(toy["dot_products"], [4, 0, -2, -4])
    assert np.allclose(toy["scores"], np.array([4, 0, -2, -4]) / np.sqrt(2))
    e = np.exp(np.array([4, 0, -2, -4]) / np.sqrt(2))
    assert np.allclose(toy["weights"], e / e.sum())
    assert toy["weights"][0] == pytest.approx(0.9285, abs=1e-4)  # "animal" gets 93% of the weight
    assert np.allclose(toy["output"].sum(), 1.0)


def test_weights_sum_to_one_and_shapes():
    rng = make_rng(0)
    queries, keys, values = (
        rng.normal(size=(3, 8)),
        rng.normal(size=(5, 8)),
        rng.normal(size=(5, 4)),
    )
    output, weights = attention(queries, keys, values)
    assert output.shape == (3, 4)
    assert weights.shape == (3, 5)
    assert np.allclose(weights.sum(axis=-1), 1.0)
    assert (weights > 0).all()


def test_sharp_attention_becomes_a_dictionary_lookup():
    keys = np.eye(4)  # four keys that have nothing in common
    values = make_rng(1).normal(size=(4, 3))
    query = np.array([0.0, 50.0, 10.0, 0.0])  # a very loud query that matches key 1 best
    output, weights = attention(query[None, :], keys, values)
    assert weights[0, 1] > 0.999
    assert np.allclose(output[0], hard_lookup(query, keys, values), atol=1e-3)


def test_zero_query_averages_the_values():
    values = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    output, weights = attention(np.zeros((1, 2)), np.ones((3, 2)), values)
    assert np.allclose(weights, 1 / 3)
    assert np.allclose(output[0], values.mean(axis=0))


def test_matches_pytorch():
    rng = make_rng(2)
    queries, keys, values = (
        rng.normal(size=(4, 16)),
        rng.normal(size=(7, 16)),
        rng.normal(size=(7, 5)),
    )
    output, _ = attention(queries, keys, values)
    expected = F.scaled_dot_product_attention(
        torch.tensor(queries), torch.tensor(keys), torch.tensor(values)
    )
    assert np.allclose(output, expected.numpy())


def test_export_toy_writes_what_the_page_reads(tmp_data_dir):
    export_toy()
    toy = read_json(LESSON, "toy")
    assert toy["tokens"] == ["animal", "street", "cross", "because"]
    assert toy["weights"][0] == pytest.approx(0.92853)
    assert toy["hard_output"] == [1.0, 0.0, 0.0]
    # Ask for "a thing that is not alive" instead and "street" wins.
    not_alive = toy["queries"][1]
    assert not_alive["query"] == [1.0, -1.0]
    assert int(np.argmax(not_alive["weights"])) == toy["tokens"].index("street")
