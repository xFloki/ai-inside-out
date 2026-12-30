"""What the test "Training models" says about its runs, checked on the runs themselves."""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import replace

import numpy as np
import pytest

from lessons.common.data import repo_root
from lessons.common.final_tests import export
from lessons.common.final_tests.runs import (
    HEALTHY,
    SETUPS,
    digits,
    evaluate,
    forward,
    gradients,
    run,
)

CHANCE = math.log(10)


@pytest.fixture(scope="module")
def results():
    return {name: run(setup) for name, setup in SETUPS.items()}


# With a learning rate this high the run is chaotic: rounding differs in the 16th digit between
# processors, and by step 310 that has grown to a loss that differs in the first. So the saved
# numbers can only be compared up to here (step 250), and after it by what the test says of them.
CHAOTIC = {"lr_too_high": 26}


def test_the_exported_file_is_what_the_code_gives(results) -> None:
    saved = json.loads((repo_root() / export.OUT).read_text(encoding="utf-8"))["runs"]
    assert set(saved) == set(results)
    for name, (_, log) in results.items():
        points = CHAOTIC.get(name, len(log["train"]))
        for key in ("train", "val"):
            assert len(saved[name][key]) == len(log[key])
            np.testing.assert_allclose(saved[name][key][:points], log[key][:points], atol=2e-3)


def test_gradients_match_finite_differences() -> None:
    X, y, _, _ = digits(20)
    rng = np.random.default_rng(1)
    params = [rng.normal(size=s) * 0.3 for s in ((64, 5), (5,), (5, 10), (10,))]
    grads = gradients(params, X, y)
    for param, grad in zip(params, grads, strict=True):
        index = np.unravel_index(np.abs(grad).argmax(), grad.shape)
        keep, eps = param[index], 1e-5
        param[index] = keep + eps
        up = evaluate(params, X, y)[0]
        param[index] = keep - eps
        down = evaluate(params, X, y)[0]
        param[index] = keep
        assert grad[index] == pytest.approx((up - down) / (2 * eps), rel=1e-4)


def test_healthy(results) -> None:
    log = results["healthy"][1]
    assert log["val_accuracy"][-1] == pytest.approx(0.97, abs=0.01)
    assert log["val"][-1] < 0.12


def test_zero_init_never_moves_a_weight(results) -> None:
    (W1, b1, W2, b2), log = results["zero_init"]
    assert not any(param.any() for param in (W1, b1, W2))
    assert b2.any()
    assert all(abs(loss - CHANCE) < 0.01 for loss in log["train"])


def test_overfit_knows_its_pictures_by_heart(results) -> None:
    log = results["overfit"][1]
    assert log["train_accuracy"][-1] == 1.0
    assert log["train"][-1] < 0.01
    assert log["val_accuracy"][-1] == pytest.approx(0.80, abs=0.01)
    assert min(log["val"]) == pytest.approx(0.62, abs=0.02)
    assert log["val"][-1] > min(log["val"]) + 0.05


def frozen_at_chance(log: dict[str, list[float]]) -> bool:
    late = [loss for step, loss in zip(log["step"], log["train"], strict=True) if step >= 430]
    return all(abs(loss - CHANCE) < 0.03 for loss in late)


def test_too_high_a_learning_rate_jumps_and_never_learns(results) -> None:
    params, log = results["lr_too_high"]
    assert SETUPS["lr_too_high"].lr == pytest.approx(5 * HEALTHY.lr)
    assert max(log["train"][:43]) - min(log["train"][1:43]) > 1
    assert min(log["train"][30:]) > 1.5
    # The run on the page ends with every hidden neuron dead. Where rounding differs a neuron can
    # survive for longer (it does with OPENBLAS_CORETYPE=Sandybridge), so here: frozen means dead.
    saved = json.loads((repo_root() / export.OUT).read_text(encoding="utf-8"))["runs"]
    assert frozen_at_chance(saved["lr_too_high"])
    if frozen_at_chance(log):
        hidden = forward(params, digits(1000)[0])[0]
        assert hidden.shape[1] == 64
        assert not hidden.any()


def test_too_low_a_learning_rate_is_still_falling(results) -> None:
    log = results["lr_too_low"][1]
    assert HEALTHY.lr / SETUPS["lr_too_low"].lr == pytest.approx(600)
    assert log["train"][-1] > 2.2
    assert (np.diff(log["train"]) < 0).all()
    assert max(np.abs(np.subtract(log["train"], log["val"]))) < 0.06


def test_shuffled_labels_can_only_be_memorized(results) -> None:
    log = results["shuffled_labels"][1]
    assert log["train"][-1] < 1 < log["train"][0]
    assert log["val"][-1] > 5
    assert 0.05 < log["val_accuracy"][-1] < 0.15


def test_sorted_batches_go_in_waves(results) -> None:
    healthy, waves = results["healthy"][1]["train"], results["sorted_batches"][1]["train"]

    def climbs(log: list[float]) -> float:
        return sum(max(0.0, b - a) for a, b in itertools.pairwise(log))

    assert climbs(waves) > 10 * climbs(healthy)
    assert waves[-1] < 0.6


def test_sorted_batches_answer_seven_after_the_sevens() -> None:
    _, y, X_val, _ = digits(HEALTHY.n_train)
    after_sevens = int((y <= 7).sum()) // HEALTHY.batch_size
    params, _ = run(replace(SETUPS["sorted_batches"], steps=after_sevens - 1), points=1)
    assert (forward(params, X_val)[1].argmax(axis=1) == 7).mean() > 0.9
