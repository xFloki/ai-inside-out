"""Tests for m11_beyond_transformers/l02_text_diffusion. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

from itertools import pairwise

import pytest
import torch

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l02_text_diffusion import diffusion, export, with_transformers
from lessons.m11_beyond_transformers.l02_text_diffusion.model import TinyTransformer
from lessons.m11_beyond_transformers.l02_text_diffusion.schedules import PLANS
from lessons.m11_beyond_transformers.l02_text_diffusion.sentences import (
    LENGTH,
    MASK,
    all_sentences,
    decode,
    encode,
    patterns,
)


@pytest.fixture(scope="module")
def trained():
    return diffusion.load_model("diffusion")


def test_the_language_is_small_and_fits():
    sentences = all_sentences()
    assert len(sentences) == len(set(sentences)) == 305
    assert [len(group) for group in patterns()] == [125, 20, 80, 80]
    assert max(map(len, sentences)) == LENGTH == 44
    assert decode(encode("the ### key")).startswith("the ### key ")


def test_only_the_diffusion_model_looks_ahead():
    seed_everything(0)
    text = torch.randint(0, MASK, (1, LENGTH))
    changed = text.clone()
    changed[0, -1] = (text[0, -1] + 1) % MASK
    for causal in (False, True):
        model = TinyTransformer(causal)
        moved = (model(text)[0, 0] - model(changed)[0, 0]).abs().max() > 1e-6
        assert bool(moved) is not causal


def test_a_first_loss_is_that_of_a_random_guess():
    seed_everything(0)
    text = torch.tensor([encode(s).tolist() for s in all_sentences()])
    loss = diffusion.diffusion_loss(TinyTransformer(causal=False), text)
    assert 2.8 < loss.item() < 4.2  # ln(28) = 3.33


def test_each_round_writes_its_share_and_never_rewrites(trained):
    seed_everything(0)
    history = diffusion.unmask(trained, diffusion.blank(3), 4)
    hidden = [int((canvas[0] == MASK).sum()) for canvas in history]
    assert hidden == [44, 33, 22, 11, 0]
    for before, after in pairwise(history):
        written = before != MASK
        assert torch.equal(before[written], after[written])


def test_fixed_characters_stay_and_the_gap_agrees_with_them(trained):
    seed_everything(0)
    canvas = torch.tensor(encode("the ##### key opens the green ######"))[None].repeat(20, 1)
    lines = [decode(row) for row in diffusion.unmask(trained, canvas, 11)[-1].tolist()]
    assert all(line[9:30] == " key opens the green " for line in lines)
    # The model had to look to the right to know the first color.
    assert sum(line.startswith("the green key") for line in lines) >= 18


def test_more_rounds_make_better_sentences(trained):
    seed_everything(0)
    few = diffusion.share_correct(diffusion.unmask(trained, diffusion.blank(60), 4)[-1])
    many = diffusion.share_correct(diffusion.unmask(trained, diffusion.blank(60), 44)[-1])
    assert few < 0.2
    assert many > 0.8


def test_the_numbers_on_the_page():
    quality = read_json(export.LESSON, "quality")
    share = dict(zip(quality["rounds"], quality["diffusion"], strict=True))
    assert quality["n_params"] == 156_637
    assert share[1] == share[2] == 0
    assert share[44] > 0.9
    assert quality["left_to_right"] > 0.98
    assert round(share[22], 2) == 0.53
    distinct = [v["distinct"] for v in quality["diffusion_variety"]]
    assert max(distinct) < 50 < 250 < quality["left_to_right_variety"]["distinct"]
    assert quality["diffusion_variety"][-1]["patterns"][3] > 0.9  # nearly all about guards
    assert quality["random_place"] < 0.7 < 0.95 < share[44]
    assert quality["random_place_variety"]["distinct"] > 200


def test_plans_write_every_character_once():
    assert diffusion.even_plan(44, 11) == [4] * 11
    assert sum(diffusion.even_plan(19, 7)) == 19
    for plan in PLANS.values():
        assert (len(plan), sum(plan)) == (22, 44)
        assert min(plan) >= 1


def test_export_is_reproducible():
    assert export.build_runs() == export.build_runs() == read_json(export.LESSON, "runs")


def test_a_masked_language_model_can_take_the_same_step():
    seed_everything(0)
    model = with_transformers.tiny_bert()
    text = torch.tensor([encode(s).tolist() for s in all_sentences()[:8]])
    loss = with_transformers.diffusion_step_loss(model, text)
    assert 2 < loss.item() < 5  # an untrained model guesses among VOCAB characters
