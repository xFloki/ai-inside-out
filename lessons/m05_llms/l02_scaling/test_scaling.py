"""Tests for m05_llms/l02_scaling. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import math

import numpy as np
import pytest
import torch

from lessons.m05_llms.l02_scaling.gpt import GPT, GPTConfig

# A text small enough to train on in a second, with enough structure to learn.
TEXT = "the cat sat on the mat. the dog sat on the log. " * 40


# ------------------------------------------------------------------ scaling and many GPUs


def test_compute_is_six_operations_per_parameter_per_token():
    from lessons.m05_llms.l02_scaling.scaling import steps_for_budget, training_flops

    assert training_flops(1_000, 2_048) == 6 * 1_000 * 2_048
    # Twice the parameters, half the steps, for the same budget.
    assert steps_for_budget(1_000, 6 * 1_000 * 2_048 * 100) == 100
    assert steps_for_budget(2_000, 6 * 1_000 * 2_048 * 100) == 50


def test_best_size_finds_the_bottom_of_a_parabola_in_log_size():
    from lessons.m05_llms.l02_scaling.scaling import best_size

    sizes = [1e3, 1e4, 1e5, 1e6]
    losses = [(math.log(n) - math.log(3e4)) ** 2 + 1.5 for n in sizes]
    size, loss = best_size(sizes, losses)
    assert size == pytest.approx(3e4, rel=1e-6)
    assert loss == pytest.approx(1.5)


def test_power_law_recovers_its_exponent():
    from lessons.m05_llms.l02_scaling.scaling import power_law

    budgets = [1e11, 1e12, 1e13]
    k, exponent = power_law(budgets, [4.0 * b**-0.05 for b in budgets])
    assert exponent == pytest.approx(-0.05)
    assert k == pytest.approx(4.0)


def test_a_tiny_scaling_run_spends_its_budget():
    from lessons.m05_llms.l02_scaling.scaling import run_one

    result = run_one(TEXT, 1, 16, 2e9, n_eval_batches=2)
    assert result["flops"] == pytest.approx(2e9, rel=0.2)
    assert result["tokens"] == result["steps"] * 32 * 64
    assert math.isfinite(result["val_loss"])


def test_four_workers_compute_the_gradient_of_the_whole_batch():
    from lessons.m05_llms.l02_scaling.data_parallel import data_parallel_gradient, gradient

    torch.manual_seed(0)
    model = GPT(GPTConfig(vocab_size=11, block_size=8, n_layer=1, d_model=16))
    x, y = torch.randint(11, (8, 8)), torch.randint(11, (8, 8))
    full = gradient(model, x, y)
    for a, b in zip(full, data_parallel_gradient(model, x, y, n_workers=4)):
        assert torch.allclose(a, b, atol=1e-6)


def test_training_state_takes_sixteen_bytes_a_parameter():
    from lessons.m05_llms.l02_scaling.data_parallel import training_memory_gb

    assert training_memory_gb(405e9) == pytest.approx(6_480)
    assert training_memory_gb(405e9) / 80 > 80  # more than 80 GPUs of 80 GB, before activations


def test_contamination_check_finds_copies_but_not_rewordings():
    from lessons.m05_llms.l02_scaling.contamination import exam_passages, flag_contaminated

    letters = np.random.default_rng(0).integers(97, 123, 2_000)
    held_out = "".join(chr(c) for c in letters)
    passages = exam_passages(held_out, n=10, chars=40)
    assert len(passages) == 10
    assert all(len(p) == 40 for p in passages)
    training = "some other text " + passages[3] + " and more"
    flags = flag_contaminated(passages, training, n=25)
    assert flags[3]
    assert sum(flags) == 1
    assert not any(flag_contaminated([passages[3]], passages[3].upper(), n=25))


# --------------------------------------------------------------------- the committed data


def test_export_drops_the_wall_clock_and_keeps_the_runs():
    from lessons.m05_llms.l02_scaling.export import build_scaling

    result = {"runs": [{"params": 1, "seconds": 3.2}], "summary": {}, "hardware": "x"}
    assert build_scaling(result)["runs"] == [{"params": 1}]


def test_committed_scaling_data_tells_the_story_the_page_tells():
    from lessons.common.export import read_json
    from lessons.m05_llms.l02_scaling.scaling import summarize

    data = read_json("m05_llms/l02_scaling", "scaling")
    runs = data["runs"]
    assert len(runs) == 25
    best = {round(b["budget"]): b for b in data["summary"]["best"]}
    # The bottom of the curve moves right as the budget grows.
    sizes = [best[k]["best_params"] for k in sorted(best)]
    assert sizes == sorted(sizes)
    assert best[round(3e11)]["best_params"] == pytest.approx(15_000, rel=0.05)
    assert best[round(1e13)]["best_params"] == pytest.approx(185_000, rel=0.05)
    # The table of the page: the 1e13 runs.
    at = {r["params"]: r for r in runs if r["budget"] == 1e13}
    assert at[162_496]["val_loss"] == pytest.approx(1.610, abs=0.001)
    assert at[1_268_480]["steps"] == 642
    # The law fitted on three budgets, tested on the fourth.
    law = data["summary"]["loss_law"]
    assert law["exponent"] == pytest.approx(-0.061, abs=0.001)
    again = summarize(runs)
    # Recomputed from the rounded losses of the file, so close rather than equal.
    assert again["loss_law"]["exponent"] == pytest.approx(law["exponent"], rel=0.01)
    predicted = law["k"] * 1e13 ** law["exponent"]
    assert predicted == pytest.approx(1.64, abs=0.005)
    assert best[round(1e13)]["best_loss"] == pytest.approx(1.61, abs=0.005)
    size_law = data["summary"]["size_law"]
    assert size_law["exponent"] == pytest.approx(0.56, abs=0.01)
    assert size_law["k"] * 1e13 ** size_law["exponent"] == pytest.approx(99_000, rel=0.02)


def test_committed_contamination_data_tells_the_story_the_page_tells():
    from lessons.common.export import read_json

    data = read_json("m05_llms/l02_scaling", "contamination")
    runs = {r["name"]: r for r in data["runs"]}
    clean, once, four = runs["clean"], runs["leaked once"], runs["leaked four times"]
    lower = runs["leaked four times, lowercased"]
    assert 100 * (once["leaked_score"] - clean["leaked_score"]) == pytest.approx(1.7, abs=0.05)
    assert 100 * (four["leaked_score"] - clean["leaked_score"]) == pytest.approx(4.4, abs=0.05)
    assert 100 * (four["other_score"] - clean["other_score"]) == pytest.approx(1.1, abs=0.05)
    assert 100 * clean["score"] == pytest.approx(51.7, abs=0.05)
    assert 100 * four["score"] == pytest.approx(54.4, abs=0.05)
    assert clean["flagged"] == 0
    assert four["flagged_leaked"] == 100
    assert lower["flagged_leaked"] == 82


@pytest.mark.slow
def test_distributed_data_parallel_matches_our_average():
    from lessons.m05_llms.l02_scaling.data_parallel import data_parallel_gradient
    from lessons.m05_llms.l02_scaling.with_torch import WORLD, ddp_gradient, model_and_batch

    model, x, y = model_and_batch()
    ours = data_parallel_gradient(model, x, y, n_workers=WORLD)
    for a, b in zip(ddp_gradient(), ours):
        assert torch.allclose(a, b, atol=1e-6)
