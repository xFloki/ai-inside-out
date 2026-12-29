"""Tests for m05_llms/l04_fine_tuning_lora. Fast and offline: see lessons/AGENTS.md.

The experiment itself (``train.py``) takes minutes, so the tests check the mechanism on small
layers, a tiny model trained for a few steps, and the data that ``export.py`` already wrote.
"""

from __future__ import annotations

import copy

import numpy as np
import pytest
import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.export import read_json
from lessons.m05_llms.l04_fine_tuning_lora import export, train
from lessons.m05_llms.l04_fine_tuning_lora.fine_tuning_lora import (
    SMALL_A,
    SMALL_B,
    SMALL_W0,
    SMALL_X,
    LoRALinear,
    add_lora,
    count_trainable,
    lora_layers,
    lora_param_count,
    low_rank_approximation,
    low_rank_update,
    merge_lora,
    remove_lora,
)
from lessons.m05_llms.l04_fine_tuning_lora.gpt import GPT, GPTConfig

# ------------------------------------------------------------------ the idea, by hand


def test_small_example_matches_the_numbers_on_the_page():
    delta = low_rank_update(SMALL_B, SMALL_A)
    assert delta.tolist() == [
        [2.0, 1.0, 0.0, -1.0],
        [0.0, 0.0, 0.0, 0.0],
        [-2.0, -1.0, 0.0, 1.0],
        [4.0, 2.0, 0.0, -2.0],
    ]
    assert np.linalg.matrix_rank(delta) == 1
    assert (SMALL_A @ SMALL_X).tolist() == [1.0]  # 16 numbers of change act through one number
    assert (SMALL_B @ (SMALL_A @ SMALL_X)).tolist() == [1.0, 0.0, -1.0, 2.0]
    assert (SMALL_W0 @ SMALL_X).tolist() == [4.0, -2.0, 3.0, 3.0]
    assert ((SMALL_W0 + delta) @ SMALL_X).tolist() == [5.0, -2.0, 2.0, 5.0]


def test_low_rank_update_scales_by_alpha_over_r():
    B, A = np.ones((3, 2)), np.ones((2, 5))
    assert np.allclose(low_rank_update(B, A, alpha=8), 4 * (B @ A))  # 8 / 2


def test_param_count():
    assert lora_param_count(4, 4, 1) == 8
    assert lora_param_count(64, 64, 4) == 512
    assert lora_param_count(4096, 4096, 8) == 65_536  # 0.39% of 16,777,216


def test_low_rank_approximation_is_exact_at_the_true_rank():
    rng = np.random.default_rng(0)
    delta = rng.normal(size=(6, 2)) @ rng.normal(size=(2, 5))  # rank 2 by construction
    assert np.allclose(low_rank_approximation(delta, 2), delta)
    assert not np.allclose(low_rank_approximation(delta, 1), delta)


# ---------------------------------------------------------------------- the LoRA layer


def test_lora_layer_starts_as_the_frozen_layer():
    torch.manual_seed(0)
    base = nn.Linear(8, 6)
    layer = LoRALinear(base, r=2, alpha=4)
    x = torch.randn(5, 8)
    assert torch.equal(layer(x), base(x))  # B is zero, so B A is zero
    assert torch.count_nonzero(layer.B) == 0
    assert not base.weight.requires_grad
    assert count_trainable(layer) == lora_param_count(8, 6, 2) == 28


def test_delta_has_rank_at_most_r_and_merge_gives_the_same_outputs():
    torch.manual_seed(0)
    layer = LoRALinear(nn.Linear(16, 16), r=3, alpha=6)
    with torch.no_grad():
        layer.B.normal_()
    assert torch.linalg.matrix_rank(layer.delta()).item() == 3
    x = torch.randn(4, 16)
    merged = layer.merge()
    assert isinstance(merged, nn.Linear)
    assert torch.allclose(merged(x), layer(x), atol=1e-5)
    assert torch.allclose(merged.weight, layer.base.weight + 2.0 * layer.B @ layer.A)


def tiny_gpt() -> GPT:
    torch.manual_seed(0)
    return GPT(GPTConfig(vocab_size=11, block_size=8, n_layer=2, n_head=2, d_model=16))


def test_add_lora_freezes_everything_else():
    model = tiny_gpt()
    total = sum(p.numel() for p in model.parameters())
    add_lora(model, r=2, alpha=4, targets=("query", "value"))
    layers = lora_layers(model)
    assert sorted(layers) == [
        "blocks.0.attn.query",
        "blocks.0.attn.value",
        "blocks.1.attn.query",
        "blocks.1.attn.value",
    ]
    assert count_trainable(model) == 4 * lora_param_count(16, 16, 2) == 256
    assert count_trainable(model) < total
    trainable = {name for name, p in model.named_parameters() if p.requires_grad}
    assert all(name.endswith((".A", ".B")) for name in trainable)


def test_training_moves_only_the_adapter_and_removing_it_restores_the_model():
    model = tiny_gpt()
    original = copy.deepcopy(model)
    x = torch.randint(11, (4, 8), generator=torch.Generator().manual_seed(1))
    y = (x + 1) % 11  # a task the model can learn: predict the next number
    before = original(x)

    add_lora(model, r=2, alpha=4, targets=("query", "key", "value", "proj", "fc", "out"))
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-2)
    losses = []
    for _ in range(30):
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        losses.append(loss.item())
    assert losses[-1] < losses[0] - 0.2  # the adapter alone learned something

    frozen = dict(original.named_parameters())
    for name, layer in lora_layers(model).items():
        assert torch.equal(layer.base.weight, frozen[f"{name}.weight"])  # W0 never moved

    adapted = model(x)
    merged = merge_lora(copy.deepcopy(model))
    assert not lora_layers(merged)
    assert torch.allclose(merged(x), adapted, atol=1e-4)  # merging changes nothing

    remove_lora(model)
    assert torch.equal(model(x), before)  # and removing gives back the pretrained model, exactly


# --------------------------------------------------------------- the experiment's pieces


def test_new_task_is_the_old_text_in_capitals():
    tokenizer, data = train.make_tasks(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ First Citizen:\nBefore we proceed any further, hear me."
    )
    assert tokenizer.decode(data["new_train"]) == tokenizer.decode(data["old_train"]).upper()
    assert train.upper_rate("ROMEO: hi") == pytest.approx(5 / 7)
    assert train.upper_rate("123") == 0.0


def test_energy_by_rank():
    rows = export.energy_by_rank(np.array([2.0, 1.0, 1.0]), (1, 2, 3))
    assert [row["share"] for row in rows] == pytest.approx([4 / 6, 5 / 6, 1.0])


# ------------------------------------------------------------------- the exported data


def test_small_example_export_matches_the_code():
    small = export.small_example()
    assert small["full_params"] == 16
    assert small["lora_params"] == 8
    assert np.allclose(small["Wx"], [5.0, -2.0, 2.0, 5.0])


def test_exported_data_tells_the_story_of_the_page():
    data = read_json(export.LESSON, "lora")
    config, base, full = data["config"], data["base"], data["full"]
    d = config["d_model"]
    assert np.array(data["W0"]).shape == (d, d)
    assert full["trainable_params"] == config["n_params"]
    assert base["trainable_params"] == 0

    # Full fine-tuning learns the new task and forgets the old one.
    assert full["loss_new"] < base["loss_new"] - 2.0
    assert full["loss_old"] > base["loss_old"] + 2.0

    for name, targets in config["target_sets"].items():
        runs = data["lora"][name]
        assert [run["rank"] for run in runs] == config["ranks"]
        per_rank = (
            sum(2 * d if t != "fc" and t != "out" else 5 * d for t in targets) * config["n_layer"]
        )  # A and B of every adapted matrix; fc and out are 64 by 256
        for run in runs:
            r = run["rank"]
            assert run["trainable_params"] == r * per_rank
            assert np.array(run["A"]).shape == (r, d)
            assert np.array(run["B"]).shape == (d, r)
            delta = np.array(run["delta"])
            assert np.linalg.matrix_rank(delta, tol=1e-3) <= r
            assert np.allclose(
                delta, config["alpha"] / r * np.array(run["B"]) @ np.array(run["A"]), atol=2e-3
            )
            # The adapter learned something, and taking it off gives the pretrained model back.
            assert run["loss_new"] < base["loss_new"] - 1.5
            assert run["loss_old_without_adapter"] == pytest.approx(base["loss_old"], abs=1e-4)
        # More rank never hurts much, and the largest rank beats the smallest.
        assert runs[-1]["loss_new"] < runs[0]["loss_new"]

    # Adapting every linear layer beats adapting query and value only, rank for rank.
    for narrow, wide in zip(data["lora"]["attention"], data["lora"]["all"]):
        assert wide["loss_new"] < narrow["loss_new"]

    shares = [row["share"] for row in data["full_delta_energy"]]
    assert shares == sorted(shares)
    assert shares[-1] == pytest.approx(1.0)


def test_a_random_matrix_keeps_less_at_low_rank_than_the_page_says_the_trained_change_does():
    random = np.random.default_rng(0).normal(size=(64, 64))
    kept = low_rank_approximation(random, 16)
    assert round(float((kept**2).sum() / (random**2).sum()), 2) == 0.63


# ------------------------------------------------------------- distillation, synthetic data


def test_soft_label_loss_is_zero_only_when_the_student_copies_the_teacher():
    from lessons.m05_llms.l04_fine_tuning_lora.distill import soft_label_loss

    torch.manual_seed(0)
    teacher = torch.randn(2, 5, 7)
    assert soft_label_loss(teacher.clone(), teacher).item() == pytest.approx(0, abs=1e-6)
    assert soft_label_loss(torch.randn(2, 5, 7), teacher).item() > 0.1
    # Adding a constant to every logit changes no probability, so no loss.
    assert soft_label_loss(teacher + 3.0, teacher).item() == pytest.approx(0, abs=1e-6)


def test_describe_text_counts_what_a_corpus_keeps():
    from lessons.m05_llms.l04_fine_tuning_lora.distill import describe_text

    stats = describe_text("the cat sat zzq", {"the", "cat", "sat"}, {"cat", "dog"})
    assert stats["distinct_words"] == 4
    assert stats["real_word_share"] == pytest.approx(0.75)
    assert stats["rare_words_kept"] == pytest.approx(0.5)


def test_committed_distillation_data_shows_what_the_page_claims():
    data = read_json("m05_llms/l04_fine_tuning_lora", "distill")
    students = {name: round(s["val_loss"], 2) for name, s in data["students"].items()}
    assert round(data["teacher"]["val_loss"], 2) == 1.74
    assert data["teacher"]["params"] == 212_480
    assert data["students"]["hard"]["params"] == 37_680
    assert students == {
        "hard": 1.85,
        "soft": 1.85,
        "synthetic": 1.92,
        "hard, little text": 2.40,
        "soft, little text": 1.94,
    }
    shares = [round(100 * g["real_word_share"]) for g in data["generations"][1:]]
    assert shares == [61, 54, 49]
    assert data["little_data"] == 50_000
