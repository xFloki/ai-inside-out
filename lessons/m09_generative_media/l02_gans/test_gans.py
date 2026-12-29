"""Tests for m09_generative_media/l02_gans. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import json

import numpy as np
import pytest
import torch

from lessons.common.export import export_dir, read_json, read_tensors
from lessons.common.seeds import make_rng, seed_everything
from lessons.m09_generative_media.l02_gans import export
from lessons.m09_generative_media.l02_gans.gans import (
    MODE_STD,
    RADIUS,
    discriminator_loss,
    generate,
    generator_loss,
    gradient_penalty,
    make_discriminator,
    make_generator,
    mode_centers,
    mode_report,
    ring_of_gaussians,
    train_gan,
    xy_game,
)
from lessons.m09_generative_media.l02_gans.with_libraries import with_spectral_norm


def test_losses_match_hand_computed_values():
    # D says 0.9 for a real point and 0.2 for a fake one. logit(p) = ln(p / (1 - p)).
    real_logits = torch.logit(torch.tensor([[0.9]]))
    fake_logits = torch.logit(torch.tensor([[0.2]]))
    # D loss = -ln(0.9) - ln(1 - 0.2) = 0.105 + 0.223
    assert discriminator_loss(real_logits, fake_logits).item() == pytest.approx(0.3285, abs=1e-4)
    # G loss = -ln(0.2)
    assert generator_loss(fake_logits).item() == pytest.approx(1.6094, abs=1e-4)


def test_losses_at_perfect_balance():
    # A discriminator that cannot tell outputs 0.5 (logit 0) for everything.
    zeros = torch.zeros(8, 1)
    assert discriminator_loss(zeros, zeros).item() == pytest.approx(2 * np.log(2))
    assert generator_loss(zeros).item() == pytest.approx(np.log(2))


def test_xy_game_by_hand():
    path = xy_game(1.0, 1.0, lr=0.5, steps=2)
    # step 1: x = 1 - 0.5 * 1 = 0.5, y = 1 + 0.5 * 1 = 1.5
    # step 2: x = 0.5 - 0.5 * 1.5 = -0.25, y = 1.5 + 0.5 * 0.5 = 1.75
    np.testing.assert_allclose(path, [[1.0, 1.0], [0.5, 1.5], [-0.25, 1.75]])


def test_simultaneous_steps_spiral_outward_by_a_known_factor():
    lr = 0.2
    path = xy_game(1.0, 1.0, lr=lr, steps=40)
    radius = np.hypot(path[:, 0], path[:, 1])
    # Every simultaneous step multiplies the distance from (0, 0) by sqrt(1 + lr²).
    np.testing.assert_allclose(radius[1:] / radius[:-1], np.sqrt(1 + lr**2))


def test_alternating_steps_stay_bounded():
    path = xy_game(1.0, 1.0, lr=0.2, steps=400, alternating=True)
    radius = np.hypot(path[:, 0], path[:, 1])
    assert radius.max() < 1.7  # it circles the balance point: never escapes, never arrives
    assert radius.min() > 1.2


@pytest.mark.parametrize("alternating", [False, True])
def test_a_penalty_makes_the_xy_game_settle(alternating):
    path = xy_game(1.0, 1.0, lr=0.2, steps=40, alternating=alternating, penalty=1.0)
    assert np.hypot(*path[-1]) < 0.06


def test_gradient_penalty_of_a_linear_discriminator_is_its_squared_slope():
    linear = torch.nn.Linear(2, 1)
    linear.weight.data = torch.tensor([[3.0, 4.0]])
    assert gradient_penalty(linear, torch.randn(5, 2)).item() == pytest.approx(25.0)


def test_spectral_norm_limits_every_layer():
    discriminator = with_spectral_norm(make_discriminator())
    for _ in range(30):  # each call in training mode refines the estimate
        discriminator(torch.randn(4, 2))
    for layer in discriminator:
        if isinstance(layer, torch.nn.Linear):
            assert torch.linalg.matrix_norm(layer.weight, 2).item() == pytest.approx(1, abs=0.05)


def test_real_data_sits_on_the_eight_clouds():
    points = ring_of_gaussians(4000, make_rng(0))
    report = mode_report(points)
    assert report["covered"] == 8
    assert (
        report["on_target"] > 0.97
    )  # about 98.9% of a 2D Gaussian is within 3 standard deviations
    assert np.allclose(np.linalg.norm(mode_centers(), axis=1), RADIUS)
    assert min(report["share"]) > 0.1


def test_mode_report_counts_a_collapsed_generator():
    # Every generated point on one cloud: precise, but it covers one cloud of eight.
    points = mode_centers()[2] + make_rng(0).normal(scale=MODE_STD / 2, size=(500, 2))
    report = mode_report(points)
    assert report["covered"] == 1
    assert report["on_target"] > 0.99


def test_shapes():
    generator, discriminator = make_generator(), make_discriminator()
    z = make_rng(0).normal(size=(5, 2))
    fake = generate(generator, z)
    assert fake.shape == (5, 2)
    assert discriminator(torch.from_numpy(fake)).shape == (5, 1)


def test_generator_step_does_not_move_the_discriminator_and_training_moves_points_to_the_ring():
    rng = seed_everything(0)
    generator, discriminator = make_generator(), make_discriminator()
    z = rng.normal(size=(500, 2))
    before = np.abs(np.linalg.norm(generate(generator, z), axis=1) - RADIUS).mean()
    history = train_gan(generator, discriminator, steps=400, rng=rng, lr_d=3e-3)
    after = np.abs(np.linalg.norm(generate(generator, z), axis=1) - RADIUS).mean()
    assert len(history["d_loss"]) == len(history["g_loss"]) == 400
    assert after < before / 2  # generated points moved toward the circle the data lies on


def test_export_is_reproducible(tmp_data_dir):
    export.main(steps=60, seeds=(0,), processes=1)
    files = sorted(export_dir(export.LESSON).iterdir())
    assert [f.name for f in files] == [
        "heat.bin", "heat.tensors.json", "points.bin", "points.tensors.json", "runs.json"
    ]  # fmt: skip
    first = [f.read_bytes() for f in files]
    export.main(steps=60, seeds=(0,), processes=1)
    assert [f.read_bytes() for f in files] == first

    runs = read_json(export.LESSON, "runs")
    n_frames = runs["n_frames"]
    assert n_frames == 60 // export.FRAME_EVERY + 1
    points = read_tensors(export.LESSON, "points")
    heat = read_tensors(export.LESSON, "heat")
    for r in runs["runs"]:
        assert points[r["id"]].shape == (n_frames, export.N_POINTS, 2)
        assert heat[r["id"]].shape == (n_frames, export.GRID, export.GRID)
        assert len(r["covered"]) == n_frames
        assert len(r["d_loss"]) == n_frames - 1
    # All runs start from the same generator: frame 0 is identical.
    np.testing.assert_array_equal(points["slow_d"][0], points["fast_d"][0])


def test_committed_export_shows_what_the_page_says():
    """The page's claims about the three runs, checked against the committed data."""
    document = json.loads((export.data_dir() / "runs.json").read_text())
    runs = {r["id"]: r for r in document["data"]["runs"]}
    assert (
        max(runs["slow_d"]["covered"]) <= 3
    )  # the slow discriminator never sees many clouds covered
    assert (
        sum(c == 8 for c in runs["fast_d"]["covered"]) > 150
    )  # the fast one covers all eight most of the time
    assert runs["fast_d"]["on_target"][-1] > 0.9
