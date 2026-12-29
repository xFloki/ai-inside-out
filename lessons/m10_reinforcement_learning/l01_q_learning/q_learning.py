"""Q-learning from scratch: a table of numbers that learns from playing.

The table Q has one row per state and one column per action. Q[s, a] is the agent's estimate of
how much reward it will collect if it does a in s and plays well from then on.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from lessons.m10_reinforcement_learning.l01_q_learning.gridworld import ACTIONS, Gridworld

MAX_STEPS = 100  # a game that goes on for longer is stopped


# region: choose
def choose_action(q_row: np.ndarray, epsilon: float, rng) -> int:
    """Epsilon-greedy: usually the best-looking action, sometimes a random one."""
    if rng.random() < epsilon:
        return int(rng.random() * len(q_row))  # explore
    best = np.flatnonzero(q_row == q_row.max())
    return int(best[int(rng.random() * len(best))])  # exploit, ties broken at random


# endregion


# region: update
def q_update(q, state, action, reward, next_state, done, alpha, gamma) -> float:
    """Move one number of the table towards what just happened. Returns the error."""
    future = 0.0 if done else q[next_state].max()
    target = reward + gamma * future
    error = target - q[state, action]
    q[state, action] += alpha * error
    return error


# endregion


@dataclass
class Run:
    """Everything a training run produced."""

    q: np.ndarray  # (n_states, n_actions)
    returns: list[float] = field(default_factory=list)  # reward collected in each game
    paths: list[list[int]] = field(default_factory=list)  # the cells visited in each game
    actions: list[list[int]] = field(default_factory=list)


# region: train
def train(world, rng, episodes=400, epsilon=1.0, fade=True, alpha=0.5, gamma=0.9) -> Run:
    """Play many games. The table starts at zero: the agent knows nothing."""
    run = Run(q=np.zeros((world.n_states, len(ACTIONS))))
    for episode in range(episodes):
        explore = epsilon * (1 - episode / episodes) if fade else epsilon
        state, path, actions, total = world.start, [world.start], [], 0.0
        for _ in range(MAX_STEPS):
            action = choose_action(run.q[state], explore, rng)
            next_state, reward, done = world.step(state, action)
            q_update(run.q, state, action, reward, next_state, done, alpha, gamma)
            state = next_state
            path.append(state)
            actions.append(action)
            total += reward
            if done:
                break
        run.returns.append(total)
        run.paths.append(path)
        run.actions.append(actions)
    return run


# endregion


# region: greedy
def greedy_path(world: Gridworld, q: np.ndarray, max_steps: int = 40) -> list[int]:
    """Follow the best action in every cell: what the agent has learned, with no exploring."""
    state, path = world.start, [world.start]
    for _ in range(max_steps):
        state, _, done = world.step(state, int(q[state].argmax()))
        path.append(state)
        if done:
            break
    return path


# endregion
