"""Tests for m05_llms/l05_learning_from_feedback. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import math

import numpy as np
import pytest
import torch
import torch.nn.functional as F

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m05_llms.l05_learning_from_feedback import export
from lessons.m05_llms.l05_learning_from_feedback.learning_from_feedback import (
    DEFAULT_PAIRS,
    REF_LOGITS,
    REPLIES,
    dpo_grad,
    dpo_loss,
    dpo_margin,
    dpo_step,
    kl_divergence,
    log_softmax,
    sequence_log_prob,
    softmax,
    train_dpo,
)
from lessons.m05_llms.l05_learning_from_feedback.rewards import (
    ANSWER_REF_LOGITS,
    ANSWERS,
    best_policy_for_reward,
    check_answer,
    fit_reward_model,
    kl_grad,
    rlhf_objective,
    train_policy_gradient,
)
from lessons.m05_llms.l05_learning_from_feedback.with_torch import dpo_loss as dpo_loss_torch
from lessons.m05_llms.l05_learning_from_feedback.with_torch import (
    sequence_log_probs,
    train_dpo_torch,
)

# ------------------------------------------------------------------------------ DPO by hand


def test_loss_is_ln_2_before_the_policy_has_moved():
    # π = π_ref, so the margin h is 0 and the loss is -log σ(0) = ln 2, whatever β is.
    for beta in (0.1, 1.0, 5.0):
        assert dpo_loss(REF_LOGITS, REF_LOGITS, 3, 0, beta) == pytest.approx(math.log(2))


def test_margin_only_depends_on_the_two_logits_of_the_pair():
    # The log-partition term is the same for the winner and the loser, so it cancels.
    logits = np.array([0.2, -0.3, 0.0, 1.1, 0.4, -0.7])
    by_logits = (logits[3] - logits[0]) - (REF_LOGITS[3] - REF_LOGITS[0])
    assert dpo_margin(logits, REF_LOGITS, 3, 0) == pytest.approx(by_logits)


def test_first_step_from_a_uniform_start_by_hand():
    # h = 0, σ(0) = 0.5, so the push is β · 0.5 = 0.5. With lr 0.5 the winner's logit goes up
    # by 0.25 and the loser's goes down by 0.25. No other logit moves.
    start = np.zeros(6)
    assert np.allclose(dpo_grad(start, start, 3, 0, 1.0), [0.5, 0, 0, -0.5, 0, 0])
    after = dpo_step(start, start, [(3, 0)], beta=1.0, lr=0.5)
    assert np.allclose(after, [-0.25, 0, 0, 0.25, 0, 0])
    assert dpo_loss(after, start, 3, 0, 1.0) == pytest.approx(math.log(1 + math.exp(-0.5)))


def test_gradient_matches_finite_differences_and_autograd():
    rng = make_rng(0)
    logits, ref = rng.normal(size=6), rng.normal(size=6)
    beta, (w, l) = 0.7, (2, 5)
    grad = dpo_grad(logits, ref, w, l, beta)

    eps = 1e-6
    numeric = np.zeros(6)
    for i in range(6):
        step = np.zeros(6)
        step[i] = eps
        up, down = (
            dpo_loss(logits + step, ref, w, l, beta),
            dpo_loss(logits - step, ref, w, l, beta),
        )
        numeric[i] = (up - down) / (2 * eps)
    assert np.allclose(grad, numeric, atol=1e-7)

    theta = torch.tensor(logits, requires_grad=True)
    log_pi, log_ref = F.log_softmax(theta, dim=-1), F.log_softmax(torch.tensor(ref), dim=-1)
    dpo_loss_torch(log_pi[[w]], log_pi[[l]], log_ref[[w]], log_ref[[l]], beta).backward()
    assert np.allclose(grad, theta.grad.numpy())


def test_one_step_raises_the_winner_and_lowers_the_loser():
    before = softmax(REF_LOGITS)
    after = softmax(dpo_step(REF_LOGITS, REF_LOGITS, [(3, 1)], beta=1.0, lr=0.5))
    assert after[3] > before[3]
    assert after[1] < before[1]


def test_training_lowers_the_loss_and_moves_away_from_the_reference():
    history = train_dpo(REF_LOGITS, DEFAULT_PAIRS)
    assert all(a > b for a, b in zip(history["loss"], history["loss"][1:]))
    assert history["kl"][0] == 0.0
    assert all(a < b for a, b in zip(history["kl"], history["kl"][1:]))
    assert int(np.argmax(history["probs"][-1])) == 3  # the helpful reply wins
    assert np.allclose(np.sum(history["probs"], axis=1), 1.0)


def test_replies_in_no_pair_keep_their_logit():
    history = train_dpo(REF_LOGITS, DEFAULT_PAIRS)
    in_a_pair = {i for pair in DEFAULT_PAIRS for i in pair}
    for i in set(range(len(REPLIES))) - in_a_pair:
        assert history["logits"][-1][i] == REF_LOGITS[i]


def test_a_larger_beta_ends_closer_to_the_reference():
    # The loss saturates once β·h is large, so a large β is satisfied by a small margin.
    kl = [train_dpo(REF_LOGITS, DEFAULT_PAIRS, beta=beta, steps=1000)["kl"][-1] for beta in (0.5, 1, 2, 4)]  # fmt: skip
    assert kl == sorted(kl, reverse=True)


def test_kl_divergence_by_hand():
    # π = (0.5, 0.5), π_ref = (0.8, 0.2): 0.5·ln(0.5/0.8) + 0.5·ln(0.5/0.2) = 0.2231
    assert kl_divergence(np.log([0.5, 0.5]), np.log([0.8, 0.2])) == pytest.approx(0.2231, abs=1e-4)


def test_sequence_log_prob_is_the_sum_of_token_log_probs():
    assert sequence_log_prob([0.5, 0.2, 0.1]) == pytest.approx(math.log(0.01))
    probs = torch.tensor([[[0.5, 0.2, 0.2, 0.1], [0.2, 0.3, 0.3, 0.2], [0.1, 0.4, 0.4, 0.1]]])
    tokens, mask = torch.tensor([[0, 0, 0]]), torch.ones(1, 3)
    assert sequence_log_probs(probs.log(), tokens, mask).item() == pytest.approx(math.log(0.01))
    prompt_masked = torch.tensor([[0.0, 1.0, 1.0]])  # the first token belongs to the prompt
    assert sequence_log_probs(probs.log(), tokens, prompt_masked).item() == pytest.approx(
        math.log(0.02)
    )


def test_numpy_and_autograd_training_agree():
    by_hand = train_dpo(REF_LOGITS, DEFAULT_PAIRS, steps=50)["probs"][-1]
    assert np.allclose(by_hand, train_dpo_torch(REF_LOGITS, DEFAULT_PAIRS, steps=50), atol=1e-12)


# ----------------------------------------------------------------- reward model and RL


def test_reward_model_recovers_a_consistent_ranking():
    # a beats b, b beats c: the fitted rewards must be ordered a > b > c, and d stays at 0.
    r = fit_reward_model(4, [(0, 1), (1, 2)])
    assert r[0] > r[1] > r[2]
    assert r[3] == 0.0


def test_reward_model_on_the_default_pairs_ranks_helpful_first_and_rude_last():
    r = fit_reward_model(len(REPLIES), DEFAULT_PAIRS)
    assert int(np.argmax(r)) == 3
    assert int(np.argmin(r)) == 0


def test_closed_form_policy_maximizes_the_rlhf_objective():
    rewards = fit_reward_model(len(REPLIES), DEFAULT_PAIRS)
    best = best_policy_for_reward(REF_LOGITS, rewards, beta=1.0)
    rng = make_rng(1)
    for _ in range(20):
        other = best + rng.normal(scale=0.3, size=6)
        assert rlhf_objective(best, REF_LOGITS, rewards, 1.0) >= rlhf_objective(
            other, REF_LOGITS, rewards, 1.0
        )


def test_kl_gradient_matches_finite_differences():
    rng = make_rng(2)
    logits, ref = rng.normal(size=6), rng.normal(size=6)
    eps = 1e-6
    numeric = [
        (kl_divergence(logits + eps * np.eye(6)[i], ref) - kl_divergence(logits - eps * np.eye(6)[i], ref))
        / (2 * eps)
        for i in range(6)
    ]  # fmt: skip
    assert np.allclose(kl_grad(logits, ref), numeric, atol=1e-7)


def test_the_checker_rewards_only_the_right_answer():
    assert [check_answer(a) for a in ANSWERS] == [1.0, 0.0, 0.0, 0.0, 0.0, 0.0]


def test_policy_gradient_finds_the_checked_answer():
    history = train_policy_gradient(ANSWER_REF_LOGITS, ANSWERS, make_rng(0))
    assert history["probs"][0][0] == pytest.approx(softmax(ANSWER_REF_LOGITS)[0])
    assert history["probs"][-1][0] > 0.95


def test_policy_gradient_learns_nothing_when_the_right_answer_is_never_sampled():
    logits = ANSWER_REF_LOGITS.copy()
    logits[0] = -10.0  # about 4 in a million
    history = train_policy_gradient(logits, ANSWERS, make_rng(0))
    assert sum(history["batch_reward"]) == 0.0
    assert np.allclose(history["probs"][-1], history["probs"][0])


def test_log_softmax_is_stable_and_normalized():
    assert np.exp(log_softmax(np.array([1000.0, 1000.0]))).sum() == pytest.approx(1.0)
    assert np.allclose(softmax(np.zeros(4)), 0.25)


# ------------------------------------------------------------------------------ export


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    files = [tmp_data_dir / export.LESSON / name for name in ("dpo.json", "test_vectors.json")]
    first = [file.read_bytes() for file in files]
    export.main()
    assert [file.read_bytes() for file in files] == first


def test_exported_small_example_is_the_one_the_page_works_by_hand(tmp_data_dir):
    export.main()
    small = read_json(export.LESSON, "dpo")["small_example"]
    assert small["start_loss"] == pytest.approx(math.log(2), abs=1e-6)
    assert small["logits_after"] == [-0.25, 0.0, 0.0, 0.25, 0.0, 0.0]
    assert small["loss_after"] == pytest.approx(0.474077, abs=1e-6)


def test_committed_export_matches_the_code(tmp_data_dir, monkeypatch):
    export.main()
    fresh = read_json(export.LESSON, "dpo")
    monkeypatch.delenv("AIO_DATA_DIR")  # back to web/public/data
    assert read_json(export.LESSON, "dpo") == fresh
