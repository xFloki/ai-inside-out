"""Tests for m04_transformer/l09_read_a_model. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import pytest
import torch

from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l09_read_a_model import count, export
from lessons.m04_transformer.l09_read_a_model.empty_model import parameters_without_download
from lessons.m04_transformer.l09_read_a_model.parts import RMSNorm, SwiGLU
from lessons.m04_transformer.l09_read_a_model.weight_file import fold, qwen4_groups

TINY = {
    "model_type": "tiny",
    "vocab_size": 10,
    "hidden_size": 4,
    "num_hidden_layers": 1,
    "num_attention_heads": 2,
    "num_key_value_heads": 1,
    "intermediate_size": 8,
    "tie_word_embeddings": True,
}


def test_the_example_of_the_page_by_hand():
    assert count.count(TINY) == {
        "token table": 40,
        "attention": 48,
        "mlp": 96,
        "norms": 12,
        "output table": 0,
    }


@pytest.mark.parametrize("name", list(count.MODELS))
def test_the_count_explains_every_number_in_the_file(name):
    extra = count.left_over(name)
    assert extra["reason"] != "unknown"
    assert (
        sum(count.parts(name).values()) + extra["numbers"] == count.MODELS[name]["numbers_in_file"]
    )


@pytest.mark.parametrize("name", list(count.MODELS))
def test_the_count_agrees_with_transformers(name):
    from transformers import AutoConfig

    fields = dict(count.MODELS[name]["config"])
    config = AutoConfig.for_model(fields.pop("model_type"), **fields)
    assert parameters_without_download(config) == sum(count.parts(name).values())


def test_only_eight_experts_of_128_work_per_token():
    assert count.used_per_token("qwen3_moe") == 3_353_032_704
    assert count.used_per_token("smollm3") == sum(count.parts("smollm3").values())


def test_rmsnorm_matches_pytorch_and_keeps_the_mean():
    seed_everything(0)
    x = torch.randn(3, 8) + 5
    ours = RMSNorm(8)(x)
    assert torch.allclose(ours, torch.nn.RMSNorm(8, eps=1e-6)(x))
    assert torch.allclose(ours.pow(2).mean(-1), torch.ones(3))
    # LayerNorm would move the mean to 0. RMSNorm leaves it where it is.
    assert (ours.mean(-1) > 0.5).all()


def test_rmsnorm_by_hand():
    # The size of (3, 4) is the root of (9 + 16) / 2, about 3.54.
    out = RMSNorm(2)(torch.tensor([3.0, 4.0]))
    assert out.tolist() == pytest.approx([0.849, 1.131], abs=1e-3)


def test_a_closed_gate_lets_nothing_through():
    mlp = SwiGLU(4, 8)
    assert sum(p.numel() for p in mlp.parameters()) == 3 * 4 * 8
    torch.nn.init.zeros_(mlp.gate.weight)
    assert mlp(torch.randn(2, 4)).abs().max() == 0


def test_every_matrix_of_qwen4_is_in_one_group():
    data = qwen4_groups()
    assert data["total"] == 56_823_261_843
    by_id = {g["id"]: g["numbers"] for g in data["groups"]}
    assert by_id["ngram"] == 20_480_458_752
    assert by_id["experts"] == 40 * 256 * 3 * 2048 * 512


def test_export_is_exact():
    for model in export.build_models():
        assert model["total"] + model["left_over"]["numbers"] == model["in_file"]


def test_the_name_of_qwen4_counts_the_language_model_alone():
    size = {g["id"]: g["numbers"] for g in qwen4_groups()["groups"]}
    extras = size["ngram"] + size["mtp"] + size["vision"]
    assert round((sum(size.values()) - extras) / 1e9, 1) == 35.0


def test_giving_every_query_head_its_own_keys_costs_little_but_memory():
    c = count.read("smollm3")
    before = sum(count.count(c).values())
    after = sum(count.count(c | {"num_key_value_heads": 16}).values())
    assert after / before == pytest.approx(1.07, abs=0.005)


def test_swiglu_matches_the_mlp_of_smollm3_in_transformers():
    from transformers import SmolLM3Config
    from transformers.models.smollm3.modeling_smollm3 import SmolLM3MLP

    seed_everything(0)
    theirs = SmolLM3MLP(SmolLM3Config(hidden_size=8, intermediate_size=20))
    ours = SwiGLU(8, 20)
    ours.gate.weight, ours.up.weight = theirs.gate_proj.weight, theirs.up_proj.weight
    ours.down.weight = theirs.down_proj.weight
    x = torch.randn(3, 8)
    assert torch.allclose(ours(x), theirs(x))


def test_the_largest_matrix_of_a_group_is_one_matrix():
    largest = {g["id"]: g["largest"]["shape"] for g in qwen4_groups()["groups"]}
    assert largest["vision"] == [4608, 4608]
    assert largest["rest"] == [8192, 2048]


def test_blocks_fold_into_one_row():
    contents = {f"layers.{i}.mlp.fc1.weight": {"shape": [4, 8]} for i in range(12)}
    assert fold(contents) == [{"name": "layers.N.mlp.fc1.weight", "shape": [4, 8], "count": 12}]
