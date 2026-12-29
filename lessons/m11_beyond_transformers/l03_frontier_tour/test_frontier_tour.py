"""Tests for m11_beyond_transformers/l03_frontier_tour. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pytest
import torch

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l03_frontier_tour import export
from lessons.m11_beyond_transformers.l03_frontier_tour.graph import message_passing
from lessons.m11_beyond_transformers.l03_frontier_tour.maze import (
    EXIT,
    FLOOR,
    START,
    WALL,
    make_mazes,
    solve_maze,
)
from lessons.m11_beyond_transformers.l03_frontier_tour.recursive import (
    RecursiveModel,
    load_model,
    solve,
)
from lessons.m11_beyond_transformers.l03_frontier_tour.train import solved_by_round
from lessons.m11_beyond_transformers.l03_frontier_tour.with_pytorch import sparse_message_passing

REPO_DATA = Path(__file__).parents[3] / "web" / "public" / "data"


def test_a_maze_solved_by_hand():
    w, f, s, e = WALL, FLOOR, START, EXIT
    maze = np.array([[w, w, w, w, w], [w, s, f, f, w], [w, w, w, f, w], [w, f, f, e, w], [w] * 5])
    route = solve_maze(maze)
    # The two floor cells at the bottom left lead nowhere.
    assert np.argwhere(route).tolist() == [[1, 1], [1, 2], [1, 3], [2, 3], [3, 3]]


def test_every_route_is_one_unbroken_line():
    mazes, routes = make_mazes(20, 6, seed_everything(0))
    for maze, route in zip(mazes, routes, strict=True):
        assert (route <= (maze != WALL)).all()
        padded = np.pad(route, 1)
        near = sum(np.roll(padded, s, axis=(0, 1)) for s in ((0, 1), (1, 0), (0, -1), (-1, 0)))
        neighbors = near[1:-1, 1:-1]
        ends = (maze == START) | (maze == EXIT)
        assert (neighbors[ends] == 1).all()
        assert (neighbors[(route == 1) & ~ends] == 2).all()


def test_one_round_sees_three_cells_away():
    """Each use of the network looks one cell around, and a round uses it three times."""
    seed_everything(0)
    model = RecursiveModel()
    model.norm = torch.nn.Identity()  # the normalization is the one thing that sees everything
    maze = torch.zeros(1, 21, 21, dtype=torch.long)
    changed = maze.clone()
    changed[0, 10, 10] = EXIT
    for rounds in (1, 2):
        moved = (model(maze, rounds)[-1] - model(changed, rounds)[-1])[0].abs() > 1e-7
        reach = (torch.argwhere(moved) - 10).abs().max().item()
        assert reach <= 3 * rounds


def test_more_rounds_solve_more_and_bigger_mazes():
    model = load_model()
    small = solved_by_round(model, 5, 16, 60)
    assert small[0] < 0.2
    assert small[-1] > 0.9
    big = solved_by_round(model, 10, 60, 40)
    assert big[7] < big[-1]


def test_the_numbers_on_the_page():
    accuracy = read_json(export.LESSON, "accuracy")
    assert accuracy["n_params"] == sum(p.numel() for p in load_model().parameters())
    assert accuracy["trained_on"] == 5
    sizes = {k: (round(v[9], 2), round(v[59], 2)) for k, v in accuracy["sizes"].items()}
    assert sizes == {"11": (0.99, 0.97), "15": (0.75, 0.84), "21": (0.14, 0.60)}
    by_route = accuracy["by_route"]
    assert by_route["rounds"] == [10, 60, 200]
    assert 0.55 < by_route["all"]["solved"][2] < 0.65  # "close to 6 in 10" after 200 rounds
    assert round(by_route["up to 20 cells"]["solved"][1], 2) == 0.84
    assert [round(s, 2) for s in by_route["over 60 cells"]["solved"][1:]] == [0.33, 0.33]


def test_the_first_round_is_a_guess_that_later_rounds_correct():
    mazes, routes = make_mazes(100, 10, seed_everything(5))
    lit = (solve(load_model(), torch.tensor(mazes), 60) > 0.5).numpy()
    route = routes.astype(bool)
    dead_end = (mazes != 1) & ~route
    assert 0.5 < (~lit[0])[dead_end].mean() < 0.7  # more than half are dark at once
    assert 0.6 < lit[0][route].mean() < 0.75  # and so is a third of the real route
    erased = (lit[:-1] & ~lit[1:] & route).any(axis=(0, 2, 3))
    assert erased.mean() > 0.5  # pieces of the route go dark on the way


def test_messages_travel_one_edge_per_round():
    chain = np.array([[0, 1], [1, 2], [2, 3]])  # 0 - 1 - 2 - 3
    x = np.array([[1.0], [0.0], [0.0], [0.0]])
    assert (message_passing(x, chain, rounds=2)[:, 0] > 0).tolist() == [True, True, True, False]


def test_the_exercise_with_the_ring():
    ring = np.array([[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0]])
    x = np.eye(6)[:, :1]

    def rounds_needed(edges):
        return next(r for r in range(9) if (message_passing(x, edges, r) > 0).all())

    assert rounds_needed(ring) == 3
    assert rounds_needed(np.vstack([ring, [[0, 3]]])) == 2


def test_the_sparse_version_agrees():
    rng = seed_everything(0)
    edges = np.array([[0, 1], [1, 2], [2, 3], [0, 4], [4, 5], [1, 5]])
    x = rng.normal(size=(6, 3))
    sparse = sparse_message_passing(torch.tensor(x), torch.tensor(edges), rounds=3)
    assert np.allclose(sparse.numpy(), message_passing(x, edges, rounds=3))


def test_message_passing_ignores_the_order_of_the_nodes():
    rng = seed_everything(0)
    edges = np.array([[0, 1], [1, 2], [2, 0], [2, 3]])
    x = rng.normal(size=(4, 3))
    order = np.array([2, 0, 3, 1])  # node i of the new graph is node order[i] of the old one
    new_name = np.argsort(order)
    shuffled = message_passing(x[order], new_name[edges], rounds=2)
    assert np.allclose(shuffled, message_passing(x, edges, rounds=2)[order])


@pytest.mark.slow
def test_export_is_reproducible(tmp_data_dir):
    folder = tmp_data_dir / export.LESSON
    folder.mkdir(parents=True)
    for file in (REPO_DATA / export.LESSON).glob("weights.*"):
        shutil.copy(file, folder)  # the export starts from the trained weights
    export.main()
    file = tmp_data_dir / export.LESSON / "mazes.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
