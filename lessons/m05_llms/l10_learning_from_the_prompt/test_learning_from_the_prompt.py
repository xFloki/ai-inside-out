"""Tests for m05_llms/l10_learning_from_the_prompt. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import random

import pytest
import torch

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l10_learning_from_the_prompt import copy_model, export, few_shot, gpt2_heads


@pytest.fixture(scope="module")
def trained() -> dict[int, copy_model.CopyModel]:
    """One and two layers, 400 steps each: about 6 seconds together."""
    return {n: copy_model.train(n, 400) for n in (1, 2)}


@pytest.fixture(scope="module")
def tiny_gpt2():
    """A GPT-2 with 2 small blocks and random parameters. Same code path, no download."""
    from transformers import GPT2Config, GPT2LMHeadModel

    seed_everything(0)
    config = GPT2Config(
        vocab_size=60, n_positions=128, n_embd=16, n_layer=2, n_head=2, attn_implementation="eager"
    )
    return GPT2LMHeadModel(config).eval()


def test_strings_repeat_with_their_period():
    ids, period = copy_model.repeated_strings(5, torch.Generator().manual_seed(0))
    for row, p in zip(ids, period.tolist(), strict=True):
        assert torch.equal(row[p:], row[:-p])


def test_attention_never_looks_ahead():
    seed_everything(0)
    ids, _ = copy_model.repeated_strings(2, torch.Generator().manual_seed(0))
    _, attention = copy_model.CopyModel(2)(ids)
    for weights in attention:
        assert weights.triu(1).abs().max() == 0
        assert torch.allclose(weights.sum(-1), torch.ones(2, copy_model.N_TIME))


def test_the_two_steps_can_be_read_from_the_attention(trained):
    string = copy_model.to_ids("k7q2mw" * 4)[None]
    with torch.no_grad():
        _, (first, second) = trained[2](string)
    # Early letters look one place back, and the fourth k looks at the earlier 7s.
    assert first[0].diagonal(-1)[:16].mean() > 0.7
    assert second[0, 18, [1, 7, 13]].sum() > 0.7
    # Letters after place 20 stop looking back: no training string is that long.
    assert first[0].diagonal(-1)[-2:].mean() < 0.3


def test_two_layers_learn_to_copy_and_one_does_not(trained):
    ids, period = copy_model.test_strings()
    one = copy_model.evaluate(trained[1], ids, period)
    two = copy_model.evaluate(trained[2], ids, period)
    assert two.repeat_accuracy > 0.85
    assert one.repeat_accuracy < 0.35
    # Nobody can guess the first copy: no better than blind guessing (loss 3.58).
    assert two.first_loss > 3.5


def test_both_layers_are_needed(trained):
    ids, period = copy_model.test_strings()
    for layer in (0, 1):
        assert (
            copy_model.evaluate(trained[2], ids, period, switched_off=layer).repeat_accuracy < 0.3
        )


def test_one_layer_is_enough_when_the_period_never_changes(monkeypatch):
    # Then "look 11 places back" works, and the model never has to read the letters.
    monkeypatch.setattr(copy_model, "MIN_PERIOD", 12)
    monkeypatch.setattr(copy_model, "MAX_PERIOD", 12)
    model = copy_model.train(1, 300)
    ids, period = copy_model.test_strings()
    assert copy_model.evaluate(model, ids, period).repeat_accuracy > 0.95
    # One more letter in the period, and the shortcut points at the wrong place.
    monkeypatch.setattr(copy_model, "MIN_PERIOD", 13)
    monkeypatch.setattr(copy_model, "MAX_PERIOD", 13)
    ids, period = copy_model.test_strings()
    assert copy_model.evaluate(model, ids, period).repeat_accuracy < 0.1


def test_switching_a_head_off_removes_only_what_it_writes(tiny_gpt2):
    ids = gpt2_heads.random_tokens_twice(60, 0, torch.Generator().manual_seed(0))
    before = tiny_gpt2(ids).logits
    hooks = gpt2_heads.switch_off(tiny_gpt2, [(0, 1), (1, 0)])
    assert not torch.allclose(tiny_gpt2(ids).logits, before)
    for hook in hooks:
        hook.remove()
    assert torch.equal(tiny_gpt2(ids).logits, before)


def test_gpt2_export_has_one_score_per_head_and_one_result_per_count(tiny_gpt2):
    data = export.build_gpt2(tiny_gpt2, heads_off=(0, 1, 2), n_random=2)
    assert data["scores"].shape == (2, 2)
    assert len(data["off_best"]) == 3
    assert [len(row) for row in data["off_random"]] == [3, 3]
    assert not {tuple(h) for h in data["best"]} & {tuple(h) for h in data["random"][0]}


def test_the_prompt_never_contains_the_answer():
    rng = random.Random(0)
    prompt = few_shot.make_prompt("cat", 8, few_shot.LABELS["invented"], rng)
    lines = prompt.split("\n")
    assert lines[-1] == "cat:"
    assert len(lines) == 9
    assert not any(line.startswith("cat: ") for line in lines)
    assert sum(line.endswith("blick") for line in lines) == 4


def test_exported_numbers_that_the_page_quotes():
    shots = read_json(export.LESSON, "few_shot")
    invented = [r["right"] for r in shots["results"]["invented"]]
    assert invented[-1] > invented[0]
    copy = read_json(export.LESSON, "copy")
    assert copy["two_layers"][-1]["repeat_accuracy"] > 0.9
    gpt2 = read_json(export.LESSON, "gpt2")
    assert gpt2["best"][0] == [5, 5]
    assert gpt2["one_back"]["head"] == [4, 11]
    assert gpt2["one_back"]["score"] > 0.985
    assert round(gpt2["one_back"]["without_eight"]["second_right"], 2) == 0.76
