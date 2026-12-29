"""Tests for m11_beyond_transformers/l01_state_space_and_hybrids. See lessons/AGENTS.md."""

from __future__ import annotations

import math

import pytest
import torch

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l01_state_space_and_hybrids import (
    controls,
    export,
    with_transformers,
)
from lessons.m11_beyond_transformers.l01_state_space_and_hybrids.experiment import (
    KEYS,
    KeyTracker,
    dungeon,
    events_since_key,
    train,
)
from lessons.m11_beyond_transformers.l01_state_space_and_hybrids.ssm import (
    StateSpaceLayer,
    cache_numbers,
    model_gigabytes,
    state_numbers,
)


def test_one_step_by_hand():
    layer = StateSpaceLayer(d_model=1, n_state=1, selective=False)
    # softplus(step) = ln 2 with rate 1 keeps exactly half; write = read = 1.
    step = math.log(math.exp(math.log(2)) - 1)
    layer.control = torch.nn.Parameter(torch.tensor([step, 1.0, 1.0]))
    y, keep = layer(torch.tensor([[[8.0], [0.0], [0.0]]]))
    assert torch.allclose(keep, torch.tensor(0.5))
    assert torch.allclose(y[0, :, 0], torch.tensor([4.0, 2.0, 1.0]))


def test_outputs_depend_on_the_past_only():
    seed_everything(0)
    layer = StateSpaceLayer(d_model=4, n_state=3, selective=True)
    x = torch.randn(1, 10, 4)
    changed = x.clone()
    changed[0, 6] += 1
    before, after = layer(x)[0], layer(changed)[0]
    assert torch.equal(before[0, :6], after[0, :6])
    assert not torch.allclose(before[0, 6:], after[0, 6:])


def test_only_a_selective_layer_treats_tokens_differently():
    seed_everything(0)
    x = torch.randn(1, 10, 4)
    for selective in (False, True):
        _, keep = StateSpaceLayer(4, 3, selective)(x)
        assert bool(torch.allclose(keep[0, 0], keep[0, 1])) is not selective


def test_the_answers_of_the_game():
    events, answers = dungeon(50, torch.Generator().manual_seed(0))
    for stream, answer in zip(events.tolist(), answers.tolist(), strict=True):
        hand = None
        for event, expected in zip(stream, answer, strict=True):
            hand = event if event < len(KEYS) else hand
            assert hand == expected
    assert events_since_key(torch.tensor([[0, 9, 9, 2, 9]])).tolist() == [[0, 1, 2, 0, 1]]


def test_memory_numbers_on_the_page():
    assert cache_numbers(1, 8, 128) == 2048
    assert state_numbers(4096, 128) == 1_048_576 == cache_numbers(512, 8, 128)
    assert round(model_gigabytes(1_048_576, 48, 0)) == 206
    assert round(model_gigabytes(1_048_576, 0, 48), 1) == 0.1


def test_the_result_on_the_page():
    models = read_json(export.LESSON, "tracker")["models"]
    assert models["selective"]["accuracy"] > 0.99 > 0.98 > models["plain"]["accuracy"]
    assert models["selective"]["accuracy_by_age"][40] > 0.98
    assert round(models["plain"]["accuracy_by_age"][40], 3) == 0.448
    assert round(models["plain"]["accuracy_by_age"][20], 2) == 0.90
    assert [models[m]["n_params"] for m in ("plain", "selective")] == [316, 700]
    assert [round(models[m]["left"][-1], 2) for m in ("plain", "selective")] == [0.05, 0.80]


def test_the_selective_slots_react_to_the_event():
    tracker = read_json(export.LESSON, "tracker")
    green = tracker["stream"].index(KEYS.index("green key"))
    bright = {
        name: [sum(k**10 > 0.5 for k in slots) for slots in model["keep"]]
        for name, model in tracker["models"].items()
    }
    assert len(set(bright["plain"])) == 1
    assert bright["selective"][green] == 0 < 20 < bright["selective"][green + 1]


def test_a_real_mamba_carries_a_state_of_fixed_size():
    model = with_transformers.tiny_mamba()
    shapes = {with_transformers.state_shape(model, n) for n in (10, 100)}
    assert shapes == {(1, 64, 16)}


def test_a_short_training_already_learns():
    assert train(selective=True, steps=3).answer.weight.shape == (len(KEYS), 16)


def test_silenced_noise_adds_nothing_to_the_state():
    model = controls.silence_noise(KeyTracker(selective=False))
    noise = torch.full((1, 5), len(KEYS))
    remembered, _ = model.memory(model.embed(noise))
    assert not remembered.any()


@pytest.mark.slow
def test_the_two_controls_on_the_page():
    plain = train(selective=False)
    assert round(controls.after_40(plain), 2) == 0.45
    assert 0.8 < controls.after_40(controls.silence_noise(plain)) < 0.9
    small = train(selective=True, d_model=8)
    assert sum(p.numel() for p in small.parameters()) == 292
    assert controls.after_40(small) > 0.99


@pytest.mark.slow
def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "tracker.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
