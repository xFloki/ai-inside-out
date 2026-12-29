"""Tests for m09_generative_media/l05_vision_language. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l05_vision_language import export
from lessons.m09_generative_media.l05_vision_language.patches import (
    embed_patches,
    patchify,
    token_count,
)
from lessons.m09_generative_media.l05_vision_language.tiny_clip import (
    CAPTIONS,
    HELD_OUT,
    TRAIN_CAPTIONS,
    accuracy,
    clip_loss,
    draw,
    similarity,
    train,
)


@pytest.fixture(autouse=True)
def one_thread():
    """Tiny networks train fastest on one thread, above all when other tests run alongside."""
    before = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(before)


def test_patchify_a_small_image_by_hand():
    image = np.arange(16).reshape(4, 4, 1)
    assert patchify(image, 2).tolist() == [
        [0, 1, 4, 5],
        [2, 3, 6, 7],
        [8, 9, 12, 13],
        [10, 11, 14, 15],
    ]


def test_patches_and_a_matrix_are_the_convolution_real_models_use():
    rng = seed_everything(0)
    image = rng.random((12, 12, 3), dtype=np.float32)
    conv = torch.nn.Conv2d(3, 8, kernel_size=4, stride=4, bias=False)
    theirs = conv(torch.tensor(image).permute(2, 0, 1)[None])[0].flatten(1).T.detach().numpy()
    projection = conv.weight.permute(0, 2, 3, 1).reshape(8, -1).T.detach().numpy()
    assert np.allclose(patchify(image, 4) @ projection, theirs, atol=1e-6)


def test_token_counts_quoted_on_the_page():
    assert token_count(224, 32) == 49
    assert token_count(448, 16) == 784
    tokens = embed_patches(np.zeros((49, 3072)), np.zeros((3072, 8)), np.ones(8), np.zeros((50, 8)))
    assert tokens.shape == (50, 8)


def test_similarity_ignores_length():
    a = torch.tensor([[1.0, 0.0], [0.0, 2.0]])
    assert torch.allclose(similarity(a, 5 * a), torch.eye(2))


def test_loss_is_low_only_when_the_diagonal_wins():
    right = torch.eye(4)
    assert clip_loss(right, 20.0) < 0.001
    assert clip_loss(right.flip(0), 20.0) > 10
    assert clip_loss(torch.zeros(4, 4), 20.0).item() == pytest.approx(np.log(4))


def test_drawings_and_split():
    image = draw("red square", np.random.default_rng(0))
    assert image.shape == (24, 24, 3)
    assert image[..., 0].max() > 0.8 > image[..., 1].max()
    assert (len(CAPTIONS), len(TRAIN_CAPTIONS)) == (16, 14)
    seen = {word for caption in TRAIN_CAPTIONS for word in caption.split()}
    assert {word for caption in HELD_OUT for word in caption.split()} <= seen


def test_training_beats_guessing():
    rng = seed_everything(0)
    losses = []
    model = train(rng, steps=300, on_step=lambda _step, _model, loss: losses.append(loss))
    assert np.mean(losses[-20:]) < 0.5 * losses[0]
    assert accuracy(model, TRAIN_CAPTIONS, rng, per_caption=10) > 5 / 16


def test_tiny_export_is_reproducible(tmp_data_dir):
    first = export.build_tiny(steps=10, every=5)
    second = export.build_tiny(steps=10, every=5)
    assert all(
        np.array_equal(a["cosines"], b["cosines"])
        for a, b in zip(first["frames"], second["frames"], strict=True)
    )


def test_numbers_quoted_on_the_page():
    clip = read_json(export.LESSON, "clip")
    vectors = read_tensors(export.LESSON, "clip_vectors")
    labels = [label for group in clip["groups"].values() for label in group]

    photos = read_json(export.LESSON, "photos")["images"]

    def plain_photo(name: str) -> int:
        return next(i for i, p in enumerate(photos) if p["name"] == name and not p["sticker"])

    def probabilities(image: int, names: list[str]) -> np.ndarray:
        texts = vectors["texts"][[labels.index(name) for name in names]]
        logits = clip["scale"] * texts @ vectors["images"][image]
        weights = np.exp(logits - logits.max())
        return weights / weights.sum()

    four = ["a cat", "a pet", "a tiger", "breakfast"]
    assert np.allclose(probabilities(0, four)[:3], [0.731, 0.256, 0.013], atol=2e-3)
    assert probabilities(2, ["a cat", "a rocket"])[1] > 0.99  # the sticker
    tiny = read_json(export.LESSON, "tiny_clip")
    assert round(tiny["accuracy_seen"], 2) == 0.98
    assert round(tiny["accuracy_held_out"], 2) == 0.66
    assert [round(p, 2) for p in tiny["accuracy_by_pair"].values()] == [0.88, 0.48]
    temple = plain_photo("temple")
    assert np.allclose(probabilities(temple, four), [0.168, 0.277, 0.263, 0.292], atol=2e-3)
    assert probabilities(plain_photo("coins"), four)[3] == pytest.approx(0.706, abs=2e-3)
