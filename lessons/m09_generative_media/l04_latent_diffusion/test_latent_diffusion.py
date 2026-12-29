"""Tests for m09_generative_media/l04_latent_diffusion. Fast and offline: see lessons/AGENTS.md.

Training on MNIST needs a download, so these tests train on the 8 x 8 digits that ship with
scikit-learn and check the committed MNIST export against the code.
"""

from __future__ import annotations

import json

import numpy as np
import pytest
import torch
from sklearn.datasets import load_digits

from lessons.common.data import repo_root
from lessons.common.export import export_dir, read_json, read_tensors
from lessons.common.seeds import make_rng
from lessons.m09_generative_media.l04_latent_diffusion import export
from lessons.m09_generative_media.l04_latent_diffusion.latent_diffusion import (
    NO_LABEL,
    P_DROP,
    ConditionalNet,
    T,
    alpha_bars,
    diffusion_batch,
    drop_labels,
    flow_batch,
    guided,
    linear_betas,
    nearest_labels,
    path_straightness,
    predictor,
    sample_diffusion,
    sample_flow,
)
from lessons.m09_generative_media.l04_latent_diffusion.train import load_models, train_everything

COMMITTED = repo_root() / "web" / "public" / "data" / export.LESSON
TARGET = np.array([0.7, -0.4])  # a "dataset" of one point, for the exact tests


def fake_predictor(x_t: np.ndarray, t01: float, label: int) -> np.ndarray:
    """Says (1, 0) without a label and (1, 2) with one."""
    out = np.tile([1.0, 0.0], (len(x_t), 1))
    if label != NO_LABEL:
        out[:, 1] = 2.0
    return out


def test_guidance_by_hand():
    x = np.zeros((1, 2))
    # unconditional (1, 0), conditional (1, 2): the label adds (0, 2).
    np.testing.assert_allclose(guided(fake_predictor, x, 0.5, 3, scale=0.0), [[1.0, 0.0]])
    np.testing.assert_allclose(guided(fake_predictor, x, 0.5, 3, scale=1.0), [[1.0, 2.0]])
    # scale 3 goes three times as far as the label alone: (1, 0) + 3 * (0, 2)
    np.testing.assert_allclose(guided(fake_predictor, x, 0.5, 3, scale=3.0), [[1.0, 6.0]])


def test_label_dropout_rate():
    labels = np.full(20000, 7)
    dropped = drop_labels(labels, make_rng(0))
    assert set(np.unique(dropped)) == {7, NO_LABEL}
    assert np.mean(dropped == NO_LABEL) == pytest.approx(P_DROP, abs=0.01)


def test_flow_batch_is_a_straight_line_from_data_to_noise():
    x0 = np.tile(TARGET, (1000, 1))
    x_t, t, velocity = flow_batch(x0, make_rng(0))
    eps = velocity + x0  # the target is noise - data
    np.testing.assert_allclose(x_t, (1 - t)[:, None] * x0 + t[:, None] * eps)
    # Walking back along the velocity for a time t lands on the data point.
    np.testing.assert_allclose(x_t - t[:, None] * velocity, x0, atol=1e-12)


def test_diffusion_batch_matches_the_schedule():
    x0 = np.tile(TARGET, (1000, 1))
    alpha_bar = alpha_bars(linear_betas())
    x_t, t01, eps = diffusion_batch(x0, alpha_bar, make_rng(0))
    t = np.round(t01 * T).astype(int)
    assert t.min() >= 1
    assert t.max() <= T
    expected = np.sqrt(alpha_bar[t])[:, None] * x0 + np.sqrt(1 - alpha_bar[t])[:, None] * eps
    np.testing.assert_allclose(x_t, expected)


def test_a_perfect_velocity_reaches_the_data_in_one_step():
    # With one data point the true velocity at (x, t) is (x - target) / t.
    def perfect(x_t: np.ndarray, t01: float, label: int) -> np.ndarray:
        return (x_t - TARGET) / t01

    start = make_rng(0).normal(size=(50, 2))
    path = sample_flow(perfect, start, label=0, scale=1.0, n_steps=1)
    np.testing.assert_allclose(path[-1], np.tile(TARGET, (50, 1)), atol=1e-12)
    assert path_straightness(sample_flow(perfect, start, 0, 1.0, n_steps=10)) == pytest.approx(1.0)


def test_a_perfect_noise_prediction_reaches_the_data():
    alpha_bar = alpha_bars(linear_betas())

    def perfect(x_t: np.ndarray, t01: float, label: int) -> np.ndarray:
        t = round(t01 * T)
        return (x_t - np.sqrt(alpha_bar[t]) * TARGET) / np.sqrt(1 - alpha_bar[t])

    start = make_rng(0).normal(size=(50, 2))
    path = sample_diffusion(perfect, start, label=0, scale=1.0, n_steps=10)
    assert path.shape == (11, 50, 2)
    np.testing.assert_allclose(path[-1], np.tile(TARGET, (50, 1)), atol=1e-9)


def test_path_straightness_by_hand():
    straight = np.array([[[0.0, 0.0]], [[1.0, 0.0]], [[2.0, 0.0]]])
    corner = np.array([[[0.0, 0.0]], [[1.0, 0.0]], [[1.0, 1.0]]])  # travels 2, ends sqrt(2) away
    assert path_straightness(straight) == pytest.approx(1.0)
    assert path_straightness(corner) == pytest.approx(np.sqrt(2) / 2)


def test_nearest_labels_votes():
    latents = np.array([[0.0, 0.0], [0.1, 0.0], [0.0, 0.1], [5.0, 5.0], [5.1, 5.0], [5.0, 5.1]])
    labels = np.array([1, 1, 1, 4, 4, 4])
    points = np.array([[0.05, 0.05], [4.9, 5.2]])
    np.testing.assert_array_equal(nearest_labels(points, latents, labels, k=3), [1, 4])


@pytest.fixture(scope="module")
def small() -> tuple[dict, np.ndarray, np.ndarray]:
    digits = load_digits()
    images, labels = (digits.data / 16.0).astype(np.float32), digits.target.astype(np.int64)
    torch.set_num_threads(1)
    checkpoint = train_everything(images, labels, vae_epochs=30, steps=1500, log=False)
    return checkpoint, checkpoint["latents"].numpy(), labels


def test_model_shapes(small):
    model = ConditionalNet()
    out = model(torch.zeros(5, 2), torch.full((5,), 0.5), torch.full((5,), NO_LABEL))
    assert out.shape == (5, 2)
    assert model.label_embedding.weight.shape == (11, 8)  # ten digits and "no label"
    checkpoint, latents, _ = small
    assert latents.shape == (1797, 2)
    assert checkpoint["flow"]["losses"][-1] < checkpoint["flow"]["losses"][0]


def test_guidance_makes_samples_land_in_their_class(small):
    checkpoint, latents, labels = small
    models = load_models(checkpoint, n_pixels=64)
    start = make_rng(1).normal(size=(200, 2))
    for kind, sampler in export.SAMPLERS.items():
        predict = predictor(models[kind])
        hit, spread = {}, {}
        for scale in (0.0, 2.0):
            ends = [sampler(predict, start, c, scale, 20)[-1] for c in (0, 3, 6)]
            hit[scale] = np.mean(
                [np.mean(nearest_labels(e, latents, labels) == c) for e, c in zip(ends, (0, 3, 6))]
            )
            spread[scale] = np.mean([e.std(axis=0).mean() for e in ends])
        assert hit[0.0] < 0.3, kind  # without the label, a sample is the asked digit by chance
        assert hit[2.0] > hit[0.0] + 0.4, kind
        assert spread[2.0] < 0.6 * spread[0.0], kind  # and the samples are less varied


def test_export_is_reproducible(small, tmp_data_dir):
    checkpoint, latents, labels = small
    models = load_models(checkpoint, n_pixels=64)
    export.write_all(export.build(models, latents, labels, n_per_class=20))
    files = sorted(export_dir(export.LESSON).iterdir())
    assert len(files) == 7
    first = [f.read_bytes() for f in files]
    export.write_all(export.build(models, latents, labels, n_per_class=20))
    assert [f.read_bytes() for f in files] == first
    nets = read_tensors(export.LESSON, "nets")
    assert nets["diffusion/W1"].shape == (
        128,
        18,
    )  # 2 coordinates + 8 time features + 8 label numbers
    assert nets["flow/label_embedding"].shape == (11, 8)
    assert len(read_json(export.LESSON, "guidance")["diffusion"]["hit_rate"]) == len(export.SCALES)


# ------------------------------------------------- the committed MNIST export


def committed(name: str) -> dict:
    return json.loads((COMMITTED / f"{name}.json").read_text(encoding="utf-8"))["data"]


def test_committed_worked_example_adds_up():
    w = committed("guidance")["worked"]
    unconditional, conditional = np.array(w["unconditional"]), np.array(w["conditional"])
    np.testing.assert_allclose(conditional - unconditional, w["difference"], atol=2e-4)
    np.testing.assert_allclose(
        unconditional + w["scale"] * (conditional - unconditional), w["guided"], atol=1e-3
    )


def test_committed_measurements_show_what_the_page_says():
    g = committed("guidance")
    scales = g["scales"]
    for kind in ("diffusion", "flow"):
        hit, spread = dict(zip(scales, g[kind]["hit_rate"])), dict(zip(scales, g[kind]["spread"]))
        assert hit[0.0] == pytest.approx(0.1, abs=0.03)  # no label: one digit in ten by chance
        assert hit[2.0] > 0.85
        assert spread[1.0] == pytest.approx(
            g["real_spread"], abs=0.1
        )  # scale 1 is as varied as the data
        assert spread[4.0] < 0.8 * spread[1.0]  # more guidance, less variety
    assert g["real_hit_rate"] == pytest.approx(0.8, abs=0.02)
    strongest = g["diffusion"]["hit_rate_by_class"][scales.index(8.0)]
    assert max(strongest[2], strongest[9]) < 0.25  # most 2s and 9s do not count as such at 8
    patient = g["diffusion"]["hit_rate_more_steps_by_class"]
    assert g["diffusion"]["hit_rate_more_steps"] > 0.93  # shorter steps repair most of it
    assert patient[2] > 0.95  # the 2s recover
    assert patient[9] < 0.7  # the 9s do not
    steps = g["few_steps"]
    flow = dict(zip(steps, g["flow"]["distance_by_steps"]))
    diffusion = dict(zip(steps, g["diffusion"]["distance_by_steps"]))
    assert flow[2] < diffusion[2]  # with very few steps, flow matching is closer to the data
    assert flow[4] < diffusion[4]
    straight_flow = dict(zip(steps, g["flow"]["straightness_by_steps"]))
    straight_diffusion = dict(zip(steps, g["diffusion"]["straightness_by_steps"]))
    assert straight_flow[20] > straight_diffusion[20]  # and its paths are straighter
