"""Tests for m04_transformer/l07_modern_variants. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l07_modern_variants import export, with_transformers
from lessons.m04_transformer.l07_modern_variants.grouped_query import (
    DEEPSEEK_V3,
    N_WEIGHTS,
    MiniGPT,
    cache_gigabytes,
    generate,
    numbers_per_token,
    tokens_to_match,
)
from lessons.m04_transformer.l07_modern_variants.variants import (
    MixtureOfExperts,
    causal_attention,
    feature,
    linear_attention,
    tiled_attention,
)


@pytest.mark.parametrize("n_kv_head", [8, 2, 1])
def test_the_cache_changes_nothing_but_the_work(n_kv_head):
    model = MiniGPT(n_kv_head=n_kv_head, rng=seed_everything(0))
    prompt = [5, 17, 42, 8]
    assert generate(model, prompt, 20, True) == generate(model, prompt, 20, False)

    text = generate(model, prompt, 20, True)
    caches = [{} for _ in range(model.n_layer)]
    one_by_one = np.concatenate([model([token], caches) for token in text])
    assert np.allclose(one_by_one, model(text))


def test_fewer_key_heads_make_a_smaller_cache():
    sizes = {}
    for n_kv_head in (8, 2, 1):
        model = MiniGPT(n_kv_head=n_kv_head, rng=seed_everything(0))
        caches = [{} for _ in range(model.n_layer)]
        model([1, 2, 3], caches)
        sizes[n_kv_head] = caches[0]["k"].size + caches[0]["v"].size
    assert sizes == {8: 2 * 3 * 128, 2: 2 * 3 * 32, 1: 2 * 3 * 16}


def test_when_the_cache_outgrows_the_weights():
    shape = {k: v for k, v in DEEPSEEK_V3.items() if k != "n_layer"}
    lengths = {
        design: tokens_to_match(N_WEIGHTS, numbers_per_token(design, **shape), 61)
        for design in ("multi-head", "latent")
    }
    assert round(lengths["multi-head"], -4) == 340_000
    assert round(lengths["latent"], -6) == 19_000_000


def test_the_exercise():
    per_user = {n: 2 * n * 128 * 32 * 2 * 32_000 / 1e9 for n in (32, 8)}
    assert {n: int(80 // gb) for n, gb in per_user.items()} == {32: 4, 8: 19}


def test_budget_matches_the_page():
    budget = read_json(export.LESSON, "budget")
    per_token = {d["name"]: d["per_token"] for d in budget["designs"]}
    assert per_token == {
        "multi-head": 32768,
        "grouped-query": 4096,
        "multi-query": 256,
        "latent": 576,
    }
    gigabytes = {d["name"]: round(d["gb_at_128k"], 1) for d in budget["designs"]}
    assert gigabytes == {
        "multi-head": 511.7,
        "grouped-query": 64.0,
        "multi-query": 4.0,
        "latent": 9.0,
    }
    assert np.isclose(cache_gigabytes(576, 61, 128_000), 576 * 61 * 128_000 * 2 / 1e9)


def test_what_fits_on_one_card():
    data = read_json(export.LESSON, "budget")
    per_token = {
        d["name"]: d["per_token"] * data["shape"]["n_layer"] * data["bytes_each"]
        for d in data["designs"]
    }
    longest = {name: 80e9 / size for name, size in per_token.items()}
    assert longest["grouped-query"] == pytest.approx(160_000, rel=0.01)
    assert longest["multi-head"] == pytest.approx(20_000, rel=0.01)
    assert min(longest["multi-query"], longest["latent"]) > 1_000_000


def test_every_expert_is_soon_needed():
    experts = read_json(export.LESSON, "experts")
    called = [len({e for pair in experts["chosen"][:n] for e in pair}) for n in range(1, 25)]
    assert called[0] == experts["top_k"] == 2
    assert called.index(experts["n_expert"]) + 1 == 9  # all eight, after nine tokens


def test_transformers_agrees_about_the_cache():
    model = with_transformers.tiny_llama()
    prompt = torch.tensor([[5, 17, 42, 8]])
    same, shape = with_transformers.compare(model, prompt)
    assert same
    assert shape == (1, 2, 4, 16)  # two key heads for eight query heads


def test_a_token_only_uses_its_chosen_experts():
    rng = seed_everything(0)
    moe = MixtureOfExperts(d_model=8, n_expert=6, top_k=2, rng=rng)
    x = rng.normal(size=(1, 8))
    before, chosen = moe(x)
    others = [e for e in range(6) if e not in chosen[0]]
    moe.up[others] = 99.0  # break every expert that was not chosen
    assert np.array_equal(moe(x)[0], before)
    moe.up[chosen[0, 0]] = 0.0
    assert not np.allclose(moe(x)[0], before)


@pytest.mark.parametrize("tile", [1, 7, 64])
def test_tiled_attention_is_exact(tile):
    q, k, v = seed_everything(0).normal(size=(3, 50, 16))
    assert np.allclose(tiled_attention(q, k, v, tile), causal_attention(q, k, v))


def test_linear_attention_equals_its_slow_form():
    q, k, v = seed_everything(0).normal(size=(3, 20, 8))
    weights = np.tril(feature(q) @ feature(k).T)
    weights /= weights.sum(axis=1, keepdims=True)
    assert np.allclose(linear_attention(q, k, v), weights @ v)


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    files = sorted((tmp_data_dir / export.LESSON).iterdir())
    first = [file.read_bytes() for file in files]
    export.main()
    assert [file.read_bytes() for file in files] == first
