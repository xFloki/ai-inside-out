"""Tests for m04_transformer/l02_self_attention. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m04_transformer.l02_self_attention import export
from lessons.m04_transformer.l02_self_attention.self_attention import (
    causal_mask,
    multi_head_attention,
    multi_head_attention_batched,
    self_attention,
    small_example,
    stack_heads,
)
from lessons.m04_transformer.l02_self_attention.with_pytorch import self_attention_torch


def random_layer(rng, d_model=8, n_head=2):
    d_head = d_model // n_head
    heads = [
        {name: rng.normal(size=(d_model, d_head)) for name in ("w_q", "w_k", "w_v")}
        for _ in range(n_head)
    ]
    return heads, rng.normal(size=(d_model, d_model))


def test_causal_mask_is_a_lower_triangle():
    assert causal_mask(3).tolist() == [
        [True, False, False],
        [True, True, False],
        [True, True, True],
    ]


def test_small_example_matches_a_hand_computed_score():
    example = small_example()
    head = example["heads"][0]
    step = self_attention(example["x"], head["w_q"], head["w_k"], head["w_v"], causal_mask(4))
    # "the": q = [-1, -1.5], k = [-0.5, -1.5]. q·k = 0.5 + 2.25 = 2.75, divided by sqrt(2).
    assert step["q"][0].tolist() == [-1.0, -1.5]
    assert step["k"][0].tolist() == [-0.5, -1.5]
    assert step["scores"][0, 0] == pytest.approx(2.75 / np.sqrt(2))
    # "cat" may look at "the" and at itself: softmax of [-0.884, 1.237].
    e = np.exp([-1.25 / np.sqrt(2), 1.75 / np.sqrt(2)])
    assert np.allclose(step["weights"][1, :2], e / e.sum())
    assert step["weights"][1, 1] == pytest.approx(0.893, abs=1e-3)


def test_shapes_and_rows_sum_to_one():
    example = small_example()
    result = multi_head_attention(example["x"], example["heads"], example["w_o"], causal_mask(4))
    assert result["output"].shape == example["x"].shape  # same shape in, same shape out
    assert result["concat"].shape == (4, 4)
    for step in result["heads"]:
        assert step["q"].shape == step["k"].shape == step["v"].shape == (4, 2)
        assert np.allclose(step["weights"].sum(axis=-1), 1.0)


def test_mask_gives_the_future_zero_weight():
    example = small_example()
    head = example["heads"][0]
    step = self_attention(example["x"], head["w_q"], head["w_k"], head["w_v"], causal_mask(4))
    assert (step["weights"][np.triu_indices(4, k=1)] == 0).all()
    assert step["weights"][0, 0] == 1.0  # the first token can only look at itself


def test_with_a_mask_the_past_does_not_depend_on_the_future():
    rng = make_rng(0)
    heads, w_o = random_layer(rng)
    x = rng.normal(size=(5, 8))
    changed = x.copy()
    changed[4] = rng.normal(size=8)  # replace the last token

    masked = [multi_head_attention(v, heads, w_o, causal_mask(5))["output"] for v in (x, changed)]
    assert np.allclose(masked[0][:4], masked[1][:4])  # earlier tokens did not notice
    assert not np.allclose(masked[0][4], masked[1][4])

    unmasked = [multi_head_attention(v, heads, w_o)["output"] for v in (x, changed)]
    for before, after in zip(*unmasked, strict=True):
        assert not np.allclose(before, after)  # without a mask, every token noticed


def test_without_positions_shuffling_the_input_shuffles_the_output():
    rng = make_rng(1)
    heads, w_o = random_layer(rng)
    x = rng.normal(size=(5, 8))
    order = rng.permutation(5)
    out = multi_head_attention(x, heads, w_o)["output"]
    shuffled = multi_head_attention(x[order], heads, w_o)["output"]
    assert np.allclose(shuffled, out[order])  # attention alone cannot tell word order


def test_loop_and_batched_versions_agree():
    rng = make_rng(2)
    heads, w_o = random_layer(rng, d_model=12, n_head=3)
    x = rng.normal(size=(6, 12))
    stacked = stack_heads(heads)
    for mask in (None, causal_mask(6)):
        loop = multi_head_attention(x, heads, w_o, mask)["output"]
        batched = multi_head_attention_batched(x, **stacked, w_o=w_o, n_head=3, mask=mask)
        assert np.allclose(loop, batched)


def test_matches_pytorch_multihead_attention():
    rng = make_rng(3)
    d_model, n_head, n_tokens = 8, 2, 5
    heads, w_o = random_layer(rng, d_model, n_head)
    x = rng.normal(size=(n_tokens, d_model))
    stacked = stack_heads(heads)

    layer = torch.nn.MultiheadAttention(d_model, n_head, bias=False, batch_first=True).double()
    with torch.no_grad():
        # PyTorch computes x @ W.T and stores W_q, W_k, W_v stacked in one matrix.
        in_proj = np.concatenate([stacked["w_q"].T, stacked["w_k"].T, stacked["w_v"].T])
        layer.in_proj_weight.copy_(torch.tensor(in_proj))
        layer.out_proj.weight.copy_(torch.tensor(w_o.T))
    xt = torch.tensor(x)[None]  # (1, T, d_model)
    blocked = torch.tensor(~causal_mask(n_tokens))  # PyTorch marks what is forbidden
    expected, expected_weights = layer(xt, xt, xt, attn_mask=blocked, average_attn_weights=False)

    ours = multi_head_attention(x, heads, w_o, causal_mask(n_tokens))
    assert np.allclose(ours["output"], expected[0].detach().numpy())
    for i, step in enumerate(ours["heads"]):
        assert np.allclose(step["weights"], expected_weights[0, i].detach().numpy())


def test_pytorch_built_in_gives_the_same_head():
    example = small_example()
    x, head = example["x"], example["heads"][1]
    for causal in (False, True):
        mask = causal_mask(len(x)) if causal else None
        ours = self_attention(x, head["w_q"], head["w_k"], head["w_v"], mask)["output"]
        theirs = self_attention_torch(x, head["w_q"], head["w_k"], head["w_v"], causal=causal)
        np.testing.assert_allclose(ours, theirs, atol=1e-6)


def test_export_is_reproducible(tmp_data_dir):
    export.export_steps()
    file = tmp_data_dir / export.LESSON / "steps.json"
    first = file.read_bytes()
    export.export_steps()
    assert file.read_bytes() == first

    steps = read_json(export.LESSON, "steps")
    assert steps["tokens"] == ["the", "cat", "sat", "down"]
    assert steps["causal"]["heads"][0]["scores"][0][1] is None  # masked: -inf is written as null
    assert steps["full"]["heads"][0]["scores"][0][1] is not None
    assert np.allclose(np.sum(steps["causal"]["heads"][1]["weights"], axis=-1), 1.0, atol=1e-5)


def test_exported_gpt2_heads_are_distributions_and_differ():
    layer = read_json(export.LESSON, "gpt2_layer")  # the committed file under web/public/data
    weights = np.array(layer["weights"])
    n_tokens = len(layer["tokens"])
    assert weights.shape == (12, n_tokens, n_tokens)
    assert np.allclose(weights.sum(axis=-1), 1.0, atol=0.01)
    # Head 11 of layer 4 looks one step back; head 3 links "it" to "animal".
    it, animal = layer["tokens"].index(" it"), layer["tokens"].index(" animal")
    assert weights[11, it, it - 1] > 0.9
    assert weights[3, it, animal] > 0.9


@pytest.mark.slow
@pytest.mark.network
def test_gpt2_export_matches_the_model():
    from lessons.m04_transformer.l02_self_attention.gpt2_heads import layer_attention

    fresh = layer_attention()
    stored = read_json(export.LESSON, "gpt2_layer")
    assert fresh["tokens"] == stored["tokens"]
    assert np.allclose(fresh["weights"], stored["weights"], atol=2e-3)
