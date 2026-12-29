"""Tests a learner can read to check their understanding."""

import numpy as np
import pytest
import torch

from lessons.common.seeds import make_rng
from lessons.m10_reinforcement_learning.l01_q_learning import export
from lessons.m10_reinforcement_learning.l01_q_learning.gridworld import Gridworld
from lessons.m10_reinforcement_learning.l01_q_learning.q_learning import (
    choose_action,
    greedy_path,
    q_update,
    train,
)
from lessons.m10_reinforcement_learning.l01_q_learning.with_pytorch import q_table, td_step

UP, RIGHT, DOWN, LEFT = range(4)


def test_walls_stop_you_and_chests_end_the_game():
    world = Gridworld(("S#", ".C"))
    assert world.step(0, RIGHT) == (0, 0.0, False)  # a wall
    assert world.step(0, UP) == (0, 0.0, False)  # the edge
    assert world.step(0, DOWN) == (2, 0.0, False)
    assert world.step(2, RIGHT) == (3, 10.0, True)


def test_update_matches_the_worked_example():
    """The corridor on the page: three cells, then 10 points. Value seeps back one cell a game."""
    q = np.zeros((4, 1))
    seen = []
    for _ in range(3):
        for state in range(3):
            q_update(q, state, 0, 10.0 if state == 2 else 0.0, state + 1, state == 2, 0.5, 0.9)
        seen.append(q[:3, 0].tolist())
    np.testing.assert_allclose(seen[0], [0, 0, 5])
    np.testing.assert_allclose(seen[1], [0, 2.25, 7.5])
    np.testing.assert_allclose(seen[2], [1.0125, 4.5, 8.75])


def test_epsilon_is_the_share_of_random_moves():
    q_row = np.array([0.0, 1.0, 0.0, 0.0])
    rng = make_rng(0)
    assert {choose_action(q_row, 0.0, rng) for _ in range(100)} == {RIGHT}
    picks = [choose_action(q_row, 0.4, rng) for _ in range(5000)]
    # Random moves pick the best action too: 0.6 + 0.4 / 4 = 0.7
    assert np.mean(np.array(picks) == RIGHT) == pytest.approx(0.7, abs=0.03)


def test_agent_that_explores_first_learns_the_true_values():
    world = Gridworld()
    run = train(world, make_rng(0))
    path = greedy_path(world, run.q)
    assert world.tile(path[-1]) == "C"
    assert len(path) - 1 == 9
    # A reward of 10 that is nine moves away is worth 10 * 0.9^8 now.
    assert run.q[world.start].max() == pytest.approx(10 * 0.9**8, abs=0.01)


def test_agent_that_never_explores_settles_for_the_small_chest():
    world = Gridworld()
    ends = [
        world.tile(greedy_path(world, train(world, make_rng(s), epsilon=0.0).q)[-1])
        for s in range(20)
    ]
    assert ends.count("c") >= 15


def test_impatient_agent_prefers_the_near_chest():
    world = Gridworld()
    run = train(world, make_rng(0), gamma=0.5)
    assert world.tile(greedy_path(world, run.q)[-1]) == "c"


def test_pytorch_step_is_the_same_update():
    q = np.array([[0.0, 2.0], [1.0, 4.0]])
    table = q_table(2, 2)
    table.weight.data = torch.tensor(q, dtype=torch.float32)
    optimizer = torch.optim.SGD(table.parameters(), lr=0.5)
    td_step(table, optimizer, torch.tensor(0), 1, 1.0, torch.tensor(1), False)
    q_update(q, 0, 1, 1.0, 1, False, alpha=0.5, gamma=0.9)
    np.testing.assert_allclose(table.weight.detach().numpy(), q, rtol=1e-6)


def test_star_run_is_reproducible_and_ends_at_the_big_chest():
    first, second = export.star_run(), export.star_run()
    assert first["returns"] == second["returns"]
    assert "".join(first["level"])[first["greedy_path"][-1]] == "C"


def test_the_chest_whose_trail_reaches_the_start_first_wins():
    """Without exploring, the first value above zero at the start decides where the agent ends up."""
    world = Gridworld()
    for seed in range(60):
        q, rng, first = np.zeros((world.n_states, 4)), make_rng(seed), None
        for _ in range(400):
            state, done, moves = world.start, False, 0
            while not done and moves < 100:
                action = choose_action(q[state], 0.0, rng)
                after, reward, done = world.step(state, action)
                q_update(q, state, action, reward, after, done, 0.5, 0.9)
                state, moves = after, moves + 1
                if first is None and q[world.start].max() > 0:
                    first = world.tile(greedy_path(world, q)[-1])
        assert world.tile(greedy_path(world, q)[-1]) == first


def test_most_agents_that_settled_for_less_had_opened_the_big_chest():
    returns, settled = [], 0
    world = Gridworld()
    for seed in range(60):
        run = train(world, make_rng(seed), 400, 0.0, False)
        if world.tile(greedy_path(world, run.q)[-1]) == "c":
            settled += 1
            returns.append(10 in run.returns)
    assert settled == 54
    assert sum(returns) == 33
