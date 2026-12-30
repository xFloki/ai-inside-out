"""Tests for m09_generative_media/l03_diffusion. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import json

import numpy as np
import pytest
import torch

from lessons.common.data import repo_root
from lessons.common.export import export_dir, read_json, read_tensors
from lessons.common.seeds import make_rng, seed_everything
from lessons.m09_generative_media.l03_diffusion import export
from lessons.m09_generative_media.l03_diffusion.diffusion import (
    SHAPES,
    Denoiser,
    T,
    alpha_bars,
    cloud_distance,
    cosine_betas,
    forward_chain,
    linear_betas,
    p_sample_step,
    predictor,
    q_sample,
    respace,
    sample,
    shape_points,
    time_features,
    train,
)
from lessons.m09_generative_media.l03_diffusion.train import load_model, train_all, train_one
from lessons.m09_generative_media.l03_diffusion.with_libraries import diffusers_schedule

COMMITTED = repo_root() / "web" / "public" / "data" / export.LESSON


@pytest.fixture(autouse=True)
def _one_thread():
    """Small tensors train several times faster on one thread than on many."""
    before = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(before)


def test_schedules_start_clean_and_end_as_noise():
    for betas in (linear_betas(), cosine_betas()):
        alpha_bar = alpha_bars(betas)
        assert len(betas) == T + 1
        assert alpha_bar[0] == 1.0  # step 0 is the clean data
        assert alpha_bar[-1] < 1e-3  # step T keeps less than 0.1% of the signal variance
        assert np.all(np.diff(alpha_bar) < 0)  # every step destroys a little more


def test_linear_schedule_by_hand():
    betas = linear_betas()
    assert betas[1] == pytest.approx(5e-4)
    assert betas[T] == pytest.approx(0.1)
    # alpha_bar_2 = (1 - beta_1) * (1 - beta_2)
    assert alpha_bars(betas)[2] == pytest.approx((1 - betas[1]) * (1 - betas[2]))


def test_linear_schedule_destroys_the_signal_earlier_than_cosine():
    linear, cosine = alpha_bars(linear_betas()), alpha_bars(cosine_betas())
    halfway = T // 2
    assert linear[halfway] < 0.1  # less than 10% of the signal variance left at half time
    assert cosine[halfway] == pytest.approx(0.49, abs=0.02)  # the cosine schedule keeps half


def test_q_sample_by_hand():
    alpha_bar = np.array([1.0, 0.64])  # sqrt = 0.8, and sqrt(1 - 0.64) = 0.6
    x0, eps = np.array([[1.0, -2.0]]), np.array([[0.5, 1.0]])
    # 0.8 * (1, -2) + 0.6 * (0.5, 1) = (1.1, -1.0)
    np.testing.assert_allclose(q_sample(x0, np.array([1]), eps, alpha_bar), [[1.1, -1.0]])


def test_step_by_step_and_one_jump_agree_in_distribution():
    rng = make_rng(0)
    x0 = np.tile([[0.8, -0.3]], (20000, 1))
    betas = linear_betas()
    alpha_bar = alpha_bars(betas)
    chain = forward_chain(x0, betas, rng)
    assert chain.shape == (T + 1, 20000, 2)
    for t in (20, 80, T):
        jump = q_sample(x0, np.full(len(x0), t), rng.normal(size=x0.shape), alpha_bar)
        np.testing.assert_allclose(chain[t].mean(axis=0), jump.mean(axis=0), atol=0.03)
        np.testing.assert_allclose(chain[t].std(axis=0), jump.std(axis=0), atol=0.03)
    # At the end nothing of x0 is left: mean 0, standard deviation 1.
    np.testing.assert_allclose(chain[T].mean(axis=0), 0.0, atol=0.03)
    np.testing.assert_allclose(chain[T].std(axis=0), 1.0, atol=0.03)


def test_reverse_step_with_the_true_noise_recovers_the_previous_mean():
    # If the network predicted the noise perfectly, one reverse step from x_1 gives x_0 exactly.
    betas = linear_betas()
    alpha_bar = alpha_bars(betas)
    x0, eps = np.array([[0.4, -0.7]]), np.array([[1.3, -0.2]])
    x1 = q_sample(x0, np.array([1]), eps, alpha_bar)
    back = p_sample_step(x1, eps, np.zeros((1, 2)), betas[1], alpha_bar[1])
    np.testing.assert_allclose(back, x0, atol=1e-12)


def test_respace_keeps_the_total_noise():
    alpha_bar = alpha_bars(linear_betas())
    for n in (5, 10, 50, T):
        steps, betas = respace(alpha_bar, n)
        assert len(steps) == n
        assert steps[0] == T
        assert np.all(np.diff(steps) < 0)
        # The product of (1 - beta) over the chosen steps is still alpha_bar_T.
        assert np.prod(1 - betas) == pytest.approx(alpha_bar[T])
    steps, betas = respace(alpha_bar, T)
    np.testing.assert_allclose(betas, linear_betas()[T:0:-1])  # all steps: the original betas


def test_shapes_fit_the_view():
    for name in SHAPES:
        points = shape_points(name, 500, make_rng(0))
        assert points.shape == (500, 2)
        assert np.abs(points).max() < 1.2


def test_model_shapes():
    model = Denoiser()
    assert time_features(torch.tensor([0.0, 0.5, 1.0])).shape == (3, 8)
    assert model(torch.zeros(5, 2), torch.full((5,), 0.5)).shape == (5, 2)
    assert sum(p.numel() for p in model.parameters()) == 9154


def test_training_learns_to_denoise():
    rng = seed_everything(0)
    data = shape_points("moons", 2000, rng)
    alpha_bar = alpha_bars(linear_betas())
    model = Denoiser()
    losses = train(model, data, alpha_bar, steps=1500, rng=rng)
    # Predicting "no noise" would score 1.0 (the variance of the noise).
    assert np.mean(losses[-100:]) < 0.35
    noise = rng.normal(size=(400, 2))
    samples = sample(predictor(model), noise, alpha_bar, rng, n_sampling_steps=50)[-1]
    reference = shape_points("moons", 400, rng)
    assert cloud_distance(samples, reference) < 0.6 * cloud_distance(noise, reference)


def test_training_is_reproducible():
    torch.set_num_threads(1)
    first, second = (
        train_one("letters", "cosine", steps=100),
        train_one("letters", "cosine", steps=100),
    )
    assert first["losses"] == second["losses"]


def test_export_is_reproducible(tmp_data_dir):
    torch.set_num_threads(1)
    checkpoint = train_all(steps=100, log=False)
    export.write_all(export.build(checkpoint, n_quality=40))
    files = sorted(export_dir(export.LESSON).iterdir())
    assert [f.name for f in files] == [
        "check.json", "denoisers.bin", "denoisers.tensors.json", "schedules.json", "shapes.json"
    ]  # fmt: skip
    first = [f.read_bytes() for f in files]
    export.write_all(export.build(checkpoint, n_quality=40))
    assert [f.read_bytes() for f in files] == first
    weights = read_tensors(export.LESSON, "denoisers")
    assert weights["letters_linear/W1"].shape == (64, 10)
    assert len(read_json(export.LESSON, "shapes")["spiral"]) == export.N_SHOWN
    # The exported weights are the model: they give the same prediction as PyTorch.
    model = load_model(checkpoint, "letters", "linear")
    check = read_json(export.LESSON, "check")
    eps = predictor(model)(np.array(check["x_T"]), 1.0)
    np.testing.assert_allclose(eps, check["eps_first"], atol=1e-6)


def test_diffusers_uses_the_same_formulas():
    ours = alpha_bars(linear_betas())
    theirs = diffusers_schedule()
    np.testing.assert_allclose(theirs["alpha_bar"], ours[1:], rtol=1e-5)


# ------------------------------------------------- the committed export


def committed(name: str) -> dict:
    return json.loads((COMMITTED / f"{name}.json").read_text(encoding="utf-8"))["data"]


def test_committed_worked_example_adds_up():
    data = committed("schedules")
    for w in [data["worked"], *data["worked_other"]]:
        x0, eps, x_t = (np.array(w[k]) for k in ("x0", "eps", "x_t"))
        np.testing.assert_allclose(w["signal"] * x0 + w["noise"] * eps, x_t, atol=2e-4)
        assert w["signal"] ** 2 + w["noise"] ** 2 == pytest.approx(1.0, abs=1e-4)


def test_committed_quality_shows_what_the_page_says():
    quality = committed("schedules")["quality"]
    for q in quality.values():
        assert q["steps"] == [5, 10, 25, 50, 200]
        assert (
            q["distance"][-1] < 0.2 * q["noise"]
        )  # 200 steps: far closer to the data than noise is
        assert q["distance"][-1] > q["data"]  # but not as close as real data
    # More steps help: 200 steps beat 5 steps for every model.
    assert all(q["distance"][-1] < q["distance"][0] for q in quality.values())
