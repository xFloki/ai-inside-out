"""Policy gradients from scratch: make the moves that worked out well more likely.

The policy is five numbers. It looks at the pole and answers with a probability of pushing right.
Three ways to train it, each fixing a weakness of the one before:

    reinforce      wait for the end of the game, credit every move with what came after it
    baseline       the same, but compare with what was expected
    actor_critic   do not wait: judge every move by the very next prediction
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from lessons.m10_reinforcement_learning.l02_policy_gradients import cart_pole

GAMMA = 0.99


# region: policy
def look(state) -> np.ndarray:
    """The four measurements, scaled to be around 1, and a constant."""
    x, x_speed, angle, angle_speed = state
    return np.array([x / 2.4, x_speed / 2, angle / 0.21, angle_speed / 2, 1.0])


def prob_right(theta: np.ndarray, seen: np.ndarray) -> float:
    """The policy: one neuron with a sigmoid."""
    return 1 / (1 + math.exp(-float(theta @ seen)))


def grad_log_prob(theta, seen, action) -> np.ndarray:
    """The direction in which theta has to move to make this action more likely."""
    return (action - prob_right(theta, seen)) * seen


# endregion


# region: critic
def judge_features(state) -> np.ndarray:
    """What the critic looks at: a constant, squares and products, because left and right are alike."""
    x, x_speed, angle, angle_speed, one = look(state)
    squares = (x * x, x_speed**2, angle**2, angle_speed**2)
    return np.array([one, *squares, angle * angle_speed, x * x_speed, x * angle])


# endregion


# region: returns
def returns_to_go(rewards: list[float], gamma: float = GAMMA) -> np.ndarray:
    """For every move, the discounted sum of the rewards that came after it."""
    returns, future = np.zeros(len(rewards)), 0.0
    for t in reversed(range(len(rewards))):
        future = rewards[t] + gamma * future
        returns[t] = future
    return returns


# endregion


def play(theta, rng, state=None, max_steps: int = cart_pole.MAX_STEPS):
    """Play one game with the policy. Returns the states, actions and rewards."""
    state = cart_pole.reset(rng) if state is None else state
    states, actions, rewards = [], [], []
    for _ in range(max_steps):
        action = int(rng.random() < prob_right(theta, look(state)))
        states.append(state)
        actions.append(action)
        state, reward, lost = cart_pole.step(state, action)
        rewards.append(reward)
        if lost:
            break
    return states, actions, rewards


# region: reinforce
def reinforce_update(theta, w, states, actions, rewards, lr, lr_critic) -> None:
    """One update after a finished game. With lr_critic = 0 there is no baseline."""
    advantages = returns_to_go(rewards)
    if lr_critic:
        judged = np.array([judge_features(s) for s in states])  # (moves, features)
        advantages = advantages - judged @ w  # better or worse than expected?
        w += lr_critic * judged.T @ advantages / len(states)
    step = np.zeros_like(theta)
    for state, action, advantage in zip(states, actions, advantages, strict=True):
        step += advantage * grad_log_prob(theta, look(state), action)
    theta += lr * step


# endregion


# region: actor_critic
def actor_critic_game(theta, w, rng, lr, lr_critic) -> int:
    """Play one game and learn from every move as it happens. Returns the moves survived."""
    state, moves, lost = cart_pole.reset(rng), 0, False
    while not lost and moves < cart_pole.MAX_STEPS:
        action = int(rng.random() < prob_right(theta, look(state)))
        new_state, reward, lost = cart_pole.step(state, action)
        future = 0.0 if lost else judge_features(new_state) @ w
        surprise = reward + GAMMA * future - judge_features(state) @ w
        w += lr_critic * surprise * judge_features(state)  # the critic learns to predict
        theta += lr * surprise * grad_log_prob(theta, look(state), action)  # the actor to act
        state, moves = new_state, moves + 1
    return moves


# endregion


@dataclass
class Training:
    """The lengths of all games, and the policy at the games you asked for."""

    lengths: list[int] = field(default_factory=list)
    checkpoints: dict[int, np.ndarray] = field(default_factory=dict)


# Learning rates (policy, critic). The policy rate is the best of three tried for each method,
# by the average over all 400 games of 20 agents.
METHODS = {"reinforce": (0.001, 0.0), "baseline": (0.002, 0.3), "actor_critic": (0.03, 0.1)}


def train(method: str, rng, games: int = 400, keep: tuple[int, ...] = ()) -> Training:
    """Train one agent from zero with one of the three methods."""
    lr, lr_critic = METHODS[method]
    theta, w = np.zeros(5), np.zeros(8)
    run = Training()
    for game in range(games + 1):
        if game in keep:
            run.checkpoints[game] = theta.copy()
        if game == games:
            break
        if method == "actor_critic":
            run.lengths.append(actor_critic_game(theta, w, rng, lr, lr_critic))
        else:
            states, actions, rewards = play(theta, rng)
            reinforce_update(theta, w, states, actions, rewards, lr, lr_critic)
            run.lengths.append(len(actions))
    return run
