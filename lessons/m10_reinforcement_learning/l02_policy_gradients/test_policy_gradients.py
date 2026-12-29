"""Tests a learner can read to check their understanding."""

import math

import numpy as np
import pytest
import torch

from lessons.common.seeds import make_rng
from lessons.m10_reinforcement_learning.l02_policy_gradients import cart_pole
from lessons.m10_reinforcement_learning.l02_policy_gradients.policy_gradients import (
    grad_log_prob,
    look,
    play,
    prob_right,
    reinforce_update,
    returns_to_go,
    train,
)
from lessons.m10_reinforcement_learning.l02_policy_gradients.with_pytorch import policy_step


def test_one_push_matches_the_hand_computed_physics():
    """From rest and upright, a push to the right moves the cart right and tips the pole left."""
    state, reward, lost = cart_pole.step((0.0, 0.0, 0.0, 0.0), 1)
    # push = 10 / 1.1; angle_acc = -push / (0.5 * (4/3 - 0.1/1.1)); then times 0.02 s
    angle_acc = -(10 / 1.1) / (0.5 * (4 / 3 - 0.1 / 1.1))
    assert state[3] == pytest.approx(0.02 * angle_acc)
    assert state[1] == pytest.approx(0.02 * (10 / 1.1 - 0.05 * angle_acc / 1.1))
    assert (reward, lost) == (1.0, False)


def test_returns_count_only_what_comes_after():
    np.testing.assert_allclose(returns_to_go([1, 1, 1], gamma=0.5), [1.75, 1.5, 1.0])


def test_gradient_matches_finite_differences():
    theta, seen = make_rng(0).normal(size=5), make_rng(1).normal(size=5)
    for action in (0, 1):

        def log_prob(t, action=action):
            p = prob_right(t, seen)
            return math.log(p if action == 1 else 1 - p)

        numeric = [(log_prob(theta + d) - log_prob(theta - d)) / 2e-6 for d in np.eye(5) * 1e-6]
        np.testing.assert_allclose(grad_log_prob(theta, seen, action), numeric, rtol=1e-5)


def test_the_two_buttons_example():
    """The page's example: one logit, start at 50/50, learning rate 0.5, buttons pay 1 and 3."""
    one = np.array([1.0])

    def press(action, reward, baseline):
        z = np.zeros(1)
        z += 0.5 * (reward - baseline) * grad_log_prob(z, one, action)
        return prob_right(z, one)

    assert press(1, 3, 0) == pytest.approx(0.679, abs=1e-3)
    assert press(0, 1, 0) == pytest.approx(0.438, abs=1e-3)  # the worse button got likelier
    assert press(0, 1, 2) == pytest.approx(0.562, abs=1e-3)  # with a baseline it does not


def test_actor_critic_learns_to_balance():
    lengths = train("actor_critic", make_rng(0), games=200).lengths
    assert np.mean(lengths[:10]) < 60
    assert np.mean(lengths[-20:]) > 300


def test_pytorch_gives_the_same_update():
    theta = np.array([0.1, -0.2, 0.3, 0.4, 0.0])
    states, actions, rewards = play(theta, make_rng(0))
    seen = torch.tensor(np.array([look(s) for s in states]))

    # Two logits, (0, theta · seen): softmax over them is the sigmoid of our policy.
    weight = torch.tensor(theta, requires_grad=True)

    def policy(x):
        z = x @ weight
        return torch.stack([torch.zeros_like(z), z], dim=1)

    optimizer = torch.optim.SGD([weight], lr=0.001)
    advantages = torch.tensor(returns_to_go(rewards))
    policy_step(policy, optimizer, seen, torch.tensor(actions), advantages)
    reinforce_update(theta, np.zeros(8), states, actions, rewards, lr=0.001, lr_critic=0.0)
    np.testing.assert_allclose(weight.detach().numpy(), theta, rtol=1e-9)
