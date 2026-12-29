"""Tests for m05_llms/l06_efficient_inference. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l06_efficient_inference import export
from lessons.m05_llms.l06_efficient_inference.gpt2_drift import (
    kl_divergence,
    perplexity,
    quantize_state,
)
from lessons.m05_llms.l06_efficient_inference.quantize import (
    bits_per_weight,
    dequantize,
    levels_used,
    quantize,
    round_trip,
    signal_to_noise_db,
)
from lessons.m05_llms.l06_efficient_inference.with_torch import round_trip_with_torch


def gaussian(shape: tuple[int, int], seed: int = 0) -> np.ndarray:
    return np.random.default_rng(seed).normal(0, 0.05, size=shape).astype(np.float32)


def test_hand_example():
    # The example worked on the page: 3 bits give 7 levels, codes -3 … 3.
    w = np.array([0.12, -0.5, 0.33, 0.9])
    codes, scale = quantize(w, bits=3)
    assert np.isclose(scale, 0.3)
    assert codes.tolist() == [0, -2, 1, 3]
    assert np.allclose(dequantize(codes, scale), [0.0, -0.6, 0.3, 0.9])


def test_error_is_at_most_half_a_level():
    w = gaussian((8, 64))
    for bits in (2, 4, 8):
        codes, scale = quantize(w, bits)
        assert np.abs(dequantize(codes, scale) - w).max() <= scale / 2 + 1e-7
        assert (
            np.abs(codes).max() == 2 ** (bits - 1) - 1
        )  # the largest weight gets the largest code


def test_matches_pytorch():
    w = gaussian((4, 96))
    for bits in (8, 4):
        assert np.allclose(round_trip(w, bits), round_trip_with_torch(w, bits), atol=1e-6)
    # Per-row scales, against PyTorch's per-channel function.
    t = torch.from_numpy(w)
    for bits in (3, 4, 6):
        q_max = 2 ** (bits - 1) - 1
        scales = t.abs().amax(dim=1) / q_max
        zeros = torch.zeros(len(w), dtype=torch.int32)
        expected = torch.fake_quantize_per_channel_affine(t, scales, zeros, 0, -q_max, q_max)
        assert np.allclose(round_trip(w, bits, "row"), expected.numpy(), atol=1e-6)


def test_each_bit_adds_about_six_decibels():
    w = gaussian((64, 768))
    snr = [signal_to_noise_db(w, round_trip(w, bits)) for bits in (5, 6, 7, 8)]
    for gain in np.diff(snr):
        assert 5.5 < gain < 6.5


def test_an_outlier_wastes_the_grid_unless_scales_are_local():
    w = gaussian((64, 768))
    w[3, 100] = 2.0  # one weight 40 standard deviations out
    tensor, row, block = (
        signal_to_noise_db(w, round_trip(w, 4, s)) for s in ("tensor", "row", "block")
    )
    assert tensor < 3  # the error is as large as the weights themselves
    assert row > tensor + 10
    assert block > row
    assert levels_used(quantize(w, 8)[0]) < 40  # of 255 levels, most are never used
    with pytest.raises(ValueError, match="unknown scheme"):
        round_trip(w, 4, "magic")


def test_bits_per_weight_counts_the_scales():
    assert bits_per_weight((64, 768), 4, "tensor") == pytest.approx(4.0, abs=1e-3)
    assert bits_per_weight((64, 768), 4, "row") == pytest.approx(4 + 16 / 768)
    assert bits_per_weight((64, 768), 4, "block") == pytest.approx(4.5)


def test_quantize_state_keeps_the_layout_of_the_model():
    seed_everything(0)
    state = {
        "transformer.wte.weight": torch.randn(50, 32),
        "transformer.h.0.attn.c_proj.weight": torch.randn(32, 32),  # square: easy to flip wrongly
        "transformer.h.0.mlp.c_fc.weight": torch.randn(32, 64),
        "transformer.h.0.mlp.c_fc.bias": torch.randn(64),
        "lm_head.weight": torch.zeros(50, 32),
    }
    new_state, size_mb = quantize_state(state, 16, "row")
    for name in ("transformer.h.0.attn.c_proj.weight", "transformer.h.0.mlp.c_fc.weight"):
        assert new_state[name].shape == state[name].shape
        assert torch.allclose(new_state[name], state[name], atol=1e-3)
    assert torch.equal(
        new_state["transformer.h.0.mlp.c_fc.bias"], state["transformer.h.0.mlp.c_fc.bias"]
    )
    assert new_state["lm_head.weight"] is new_state["transformer.wte.weight"]
    n_weights = 50 * 32 + 32 * 32 + 32 * 64
    expected_bits = 16 * n_weights + 16 * (50 + 32 + 64) + 32 * 64  # codes, row scales, the bias
    assert size_mb == pytest.approx(expected_bits / 8 / 1e6)
    # Two bits are far worse than sixteen.
    coarse, _ = quantize_state(state, 2, "row")
    name = "transformer.h.0.mlp.c_fc.weight"
    assert (coarse[name] - state[name]).abs().mean() > 100 * (
        new_state[name] - state[name]
    ).abs().mean()


def test_perplexity_and_kl_by_hand():
    uniform = torch.full((3, 4), 0.25).log().double()
    assert perplexity(uniform, [0, 1, 2]) == pytest.approx(4.0)  # hesitating between 4 tokens
    assert kl_divergence(uniform, uniform) == pytest.approx(0.0)
    sure = torch.tensor([[0.97, 0.01, 0.01, 0.01]] * 3).log().double()
    assert kl_divergence(sure, uniform) > 1.5  # in bits


class FakeLab:
    def __init__(self) -> None:
        rng = np.random.default_rng(0)
        shapes = {
            "transformer.h.0.attn.c_attn.weight": (64, 96),
            "transformer.h.5.mlp.c_fc.weight": (64, 128),
            "transformer.wte.weight": (100, 64),
        }
        self.original = {
            k: torch.from_numpy(rng.normal(size=s).astype(np.float32)) for k, s in shapes.items()
        }


def test_export_of_weights_is_reproducible(tmp_data_dir):
    def write() -> bytes:
        samples, facts = export.build_matrices(FakeLab(), np.random.default_rng(0))
        export.write_tensors(export.LESSON, "weights", samples, seed=0)
        export.write_json(export.LESSON, "matrices", facts, seed=0, digits=4)
        export.write_json(export.LESSON, "check", export.build_check(samples), seed=0, digits=None)
        folder = tmp_data_dir / export.LESSON
        return b"".join(
            (folder / f).read_bytes() for f in ("weights.bin", "matrices.json", "check.json")
        )

    assert write() == write()
    assert read_tensors(export.LESSON, "weights")["mlp_5"].shape == (16, 64)


def test_committed_export_shows_what_the_page_claims(monkeypatch):
    monkeypatch.delenv("AIO_DATA_DIR", raising=False)
    drift = read_json(export.LESSON, "drift")
    original = drift["original"]
    by_bits = {s: {row["bits"]: row for row in rows} for s, rows in drift["settings"].items()}
    # 16 bits are indistinguishable from the original; 8 bits per row are still close.
    assert by_bits["tensor"][16]["perplexity"] == pytest.approx(original["perplexity"], rel=0.01)
    assert by_bits["row"][8]["perplexity"] < 1.1 * original["perplexity"]
    assert by_bits["row"][8]["size_mb"] < 0.26 * original["size_mb"]
    # 2 bits destroy the model in every scheme.
    for scheme in drift["schemes"]:
        assert by_bits[scheme][2]["perplexity"] > 20 * original["perplexity"]
    # Local scales survive lower bit widths than one scale per tensor.
    assert by_bits["block"][4]["perplexity"] < by_bits["tensor"][4]["perplexity"]
    # At 4 bits in blocks, the harm comes from scoring tokens with a rounded table.
    blame = drift["blame"]["block"]
    assert blame["score_tokens"] > 500
    # And nearly all of it from 3 of the 768 columns.
    # An error that is the same for every token cancels in the softmax.
    assert blame["score_shared_error"] == pytest.approx(original["perplexity"], rel=0.01)
    assert blame["score_loud_columns"] > 500 > 40 > blame["score_other_columns"]
    for part in ("read_tokens", "positions", "all_but_tables"):
        assert blame[part] < 30
    # Away from the tables, a scale per row does contain the outliers.
    assert drift["blame"]["row"]["all_but_tables"] < 40 < drift["blame"]["tensor"]["all_but_tables"]
    # The sampled rows on the page are real rows of the real matrices.
    weights = read_tensors(export.LESSON, "weights")
    facts = {m["key"]: m for m in read_json(export.LESSON, "matrices")["matrices"]}
    for key, rows in weights.items():
        assert rows.shape == (export.N_ROWS, 768)
        assert np.abs(rows).max() <= facts[key]["max_abs"] + 1e-6
    check = read_json(export.LESSON, "check")
    assert quantize(weights["mlp_5"][:1], 4, axis=1)[0][0].tolist() == check["row"]["row_codes"]
