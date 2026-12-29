"""Tests for m02_neural_networks/l06_sequences. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
import torch
from torch import nn

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l06_sequences import export
from lessons.m02_neural_networks.l06_sequences.gates import gru_step, init_cell, lstm_step
from lessons.m02_neural_networks.l06_sequences.rnn import (
    DEMO_TEXT,
    forward,
    gradient_reach,
    init_rnn,
    loss_and_grads,
    one_hot,
    rnn_step,
    sample,
    train,
)
from lessons.m02_neural_networks.l06_sequences.train import CELLS, CharModel


def test_one_step_by_hand():
    # One hidden unit, two characters. h = tanh(W_xh[:, 1] + W_hh * h_prev + b)
    p = {"W_xh": np.array([[0.5, -1.0]]), "W_hh": np.array([[2.0]]), "b_h": np.array([0.1])}
    h = rnn_step(p, one_hot(1, 2), np.array([0.3]))
    assert np.isclose(h[0], np.tanh(-1.0 + 2.0 * 0.3 + 0.1))  # tanh(-0.3) = -0.291


def test_forward_shapes_and_weight_sharing():
    rng = seed_everything(0)
    p = init_rnn(vocab_size=5, hidden_size=8, rng=rng)
    hs, logits = forward(p, [0, 3, 3, 1], np.zeros(8))
    assert hs.shape == (5, 8)
    assert logits.shape == (4, 5)
    assert np.all(np.abs(hs) <= 1.0)
    # The same character gives a different state the second time: the memory has changed.
    assert not np.allclose(hs[2], hs[3])


def test_rnn_matches_pytorch():
    rng = seed_everything(0)
    torch_rnn = nn.RNN(5, 8, batch_first=True).double()
    w = {name: value.detach().numpy() for name, value in torch_rnn.named_parameters()}
    p = init_rnn(5, 8, rng)
    p.update(W_xh=w["weight_ih_l0"], W_hh=w["weight_hh_l0"], b_h=w["bias_ih_l0"] + w["bias_hh_l0"])
    ids = [0, 3, 3, 1, 4, 2]
    hs, _ = forward(p, ids, np.zeros(8))
    x = torch.nn.functional.one_hot(torch.tensor([ids]), 5).double()
    expected, _ = torch_rnn(x)
    assert np.allclose(hs[1:], expected[0].detach().numpy())


def test_backprop_through_time_matches_nudges():
    rng = seed_everything(0)
    p = init_rnn(vocab_size=4, hidden_size=6, rng=rng)
    ids, targets = [0, 1, 2, 3, 1], [1, 2, 3, 1, 0]
    h0 = np.zeros(6)
    _, grads, _ = loss_and_grads(p, ids, targets, h0)
    eps = 1e-6
    for name in p:
        index = tuple(rng.integers(0, s) for s in p[name].shape)
        original = p[name][index]
        p[name][index] = original + eps
        up, _, _ = loss_and_grads(p, ids, targets, h0)
        p[name][index] = original - eps
        down, _, _ = loss_and_grads(p, ids, targets, h0)
        p[name][index] = original
        assert np.isclose(grads[name][index], (up - down) / (2 * eps), atol=1e-6), name


def test_lstm_and_gru_steps_match_pytorch():
    rng = seed_everything(0)
    x, h, c = rng.normal(size=5), rng.normal(size=7), rng.normal(size=7)
    tx, th, tc = (torch.from_numpy(a)[None] for a in (x, h, c))

    lstm = nn.LSTMCell(5, 7).double()
    p = {name: value.detach().numpy() for name, value in lstm.named_parameters()}
    h_new, c_new = lstm_step(p, x, h, c)
    expected_h, expected_c = lstm(tx, (th, tc))
    assert np.allclose(h_new, expected_h[0].detach().numpy())
    assert np.allclose(c_new, expected_c[0].detach().numpy())

    gru = nn.GRUCell(5, 7).double()
    p = {name: value.detach().numpy() for name, value in gru.named_parameters()}
    assert np.allclose(gru_step(p, x, h), gru(tx, th)[0].detach().numpy())


def test_open_forget_gate_carries_the_cell_state_unchanged():
    rng = seed_everything(0)
    hidden = 4
    p = init_cell(4, 3, hidden, rng)
    p["bias_ih"][hidden : 2 * hidden] = 30.0  # forget gate = 1
    p["bias_ih"][:hidden] = -30.0  # input gate = 0
    c = np.array([0.5, -0.25, 1.0, 0.0])
    h = np.zeros(hidden)
    for _ in range(100):
        h, c = lstm_step(p, rng.normal(size=3), h, c)
    assert np.allclose(c, [0.5, -0.25, 1.0, 0.0])


def test_training_lowers_the_loss_and_the_gradient_fades():
    rng = seed_everything(0)
    p, chars, losses = train(DEMO_TEXT * 20, rng, steps=600)
    assert np.mean(losses[-10:]) < 0.25 * np.mean(losses[:10])
    text = sample(p, chars, "t", 40, rng)
    assert len(text) == 41
    assert set(text) <= set(chars)
    ids = [chars.index(ch) for ch in DEMO_TEXT[:30]]
    hs, _ = forward(p, ids, np.zeros(32))
    reach = gradient_reach(p, hs)
    assert reach[0] == 1.0
    assert reach[20] < 0.05 * reach[0]  # twenty steps back, less than a twentieth is left


def test_char_models_have_the_stated_sizes():
    seed_everything(0)
    sizes = {cell: sum(p.numel() for p in CharModel(cell, 65).parameters()) for cell in CELLS}
    # recurrent layer: gates * (65 * 64 + 64 * 64 + 2 * 64), plus the 64 * 65 + 65 output layer
    assert sizes == {"rnn": 12609, "gru": 29377, "lstm": 37761}
    logits, hidden = CharModel("lstm", 65)(torch.zeros(2, 10, dtype=torch.long))
    assert logits.shape == (2, 10, 65)
    assert hidden.shape == (2, 10, 64)


def test_exported_data_is_consistent():
    """The committed files agree with each other and with what the page says about them."""
    models = read_json(export.LESSON, "models")
    hidden = read_tensors(export.LESSON, "hidden")
    influence = read_tensors(export.LESSON, "influence")
    assert [preset["text"] for preset in models["presets"]] == export.PRESETS
    for index, preset in enumerate(models["presets"]):
        T = preset["length"]
        for cell in CELLS:
            assert hidden[f"{cell}/{index}"].shape == (T, 64)
            g = influence[f"{cell}/{index}"]
            assert g.shape == (T - 1, T)
            assert np.all(np.triu(g, k=1) == 0)  # no influence from the future
            assert np.all(np.diag(g) > 0)
            probs = np.array(preset["predictions"][cell]["top_probs"])
            assert probs.shape == (T, export.TOP_K)
            assert np.all(np.diff(probs, axis=1) <= 0)
            assert np.all(probs.sum(axis=1) <= 1.0001)
    losses = {cell: models["cells"][cell]["val_loss"] for cell in CELLS}
    assert max(losses["gru"], losses["lstm"]) < losses["rnn"] < 2.0
    fading = read_json(export.LESSON, "fading")
    for cell in CELLS:
        assert fading[cell][0] == pytest.approx(1.0)
        assert fading[cell][20] < 0.01
    assert fading["lstm"][20] > 10 * fading["rnn"][20]  # the LSTM remembers further back
    # The page says the RNN keeps about 62% per character, and that at 40 back the LSTM is
    # about 15,000 times ahead.
    assert fading["rnn"][10] ** (1 / 10) == pytest.approx(0.62, abs=0.02)
    assert 10_000 < fading["lstm"][40] / fading["rnn"][40] < 20_000


def test_each_model_has_a_unit_that_tracks_spaces():
    """Nobody asked for one: it is found in the trained models and exported with its numbers."""
    models = read_json(export.LESSON, "models")
    for cell in CELLS:
        unit = models["cells"][cell]["space_unit"]
        assert 0 <= unit["unit"] < 64
        assert abs(unit["correlation"]) > 0.5
        assert unit["mean_after_space"] * unit["mean_elsewhere"] < 0  # opposite signs
    rnn = models["cells"]["rnn"]["space_unit"]
    assert rnn["unit"] == 12
    assert rnn["n_tracking"] == 13
    assert rnn["mean_after_space"] == pytest.approx(-0.90, abs=0.01)
    assert rnn["mean_elsewhere"] == pytest.approx(0.43, abs=0.01)


def test_the_lstm_reaches_back_to_the_start_of_the_line_at_the_comma():
    """The quiz on the page: after "I have a daughter," the first character leads for the LSTM."""
    models = read_json(export.LESSON, "models")
    influence = read_tensors(export.LESSON, "influence")
    text = models["presets"][0]["text"]
    t = text.index(",")
    assert t + 1 == 18
    lstm = influence["lstm/0"][t, : t + 1]
    rnn = influence["rnn/0"][t, : t + 1]
    assert lstm.argmax() == 0
    assert (lstm >= 0.1 * lstm.max()).sum() == 14
    assert rnn[0] / rnn.max() < 0.001
    # At the end of the line the LSTM's first character still has 21% of the strongest influence.
    end = influence["lstm/0"][len(text) - 2, : len(text) - 1]
    assert end[0] / end.max() == pytest.approx(0.21, abs=0.005)


@pytest.mark.slow
@pytest.mark.network
def test_export_is_reproducible(tmp_data_dir):
    """Needs Tiny Shakespeare (downloaded once) and, if there is no checkpoint, 2 minutes of training."""
    export.main()
    files = sorted((tmp_data_dir / export.LESSON).iterdir())
    first = [f.read_bytes() for f in files]
    export.main()
    assert [f.read_bytes() for f in files] == first
