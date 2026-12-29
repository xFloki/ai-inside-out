"""Tests a learner can read to check their understanding."""

import math

import pytest
import torch

from lessons.common.seeds import make_rng
from lessons.m10_reinforcement_learning.l03_search_and_self_play import export
from lessons.m10_reinforcement_learning.l03_search_and_self_play.mcts import (
    Node,
    best_move,
    search,
    simulate,
    ucb,
)
from lessons.m10_reinforcement_learning.l03_search_and_self_play.self_play import (
    new_values,
    self_play_game,
)
from lessons.m10_reinforcement_learning.l03_search_and_self_play.tic_tac_toe import (
    EMPTY,
    legal_moves,
    perfect_move,
    perfect_value,
    play,
    to_move,
    winner,
)
from lessons.m10_reinforcement_learning.l03_search_and_self_play.with_pytorch import (
    PolicyValueNet,
    alphazero_loss,
    encode,
)

CORNERS, EDGES = (2, 6), (1, 3, 5, 7)


def test_rules():
    assert to_move(EMPTY) == "X"
    assert play("X...O...X", 2) == "X.O.O...X"
    assert winner("XXX.O.O..") == "X"
    assert winner("XOXXOOOXX") == "draw"
    assert winner("X...O...X") is None


def test_perfect_play_is_a_draw_and_the_corners_are_a_trap():
    assert perfect_value(EMPTY) == 0
    after = {m: -perfect_value(play(export.TRAP, m)) for m in legal_moves(export.TRAP)}
    assert all(after[m] == -1 for m in CORNERS)
    assert all(after[m] == 0 for m in EDGES)


def test_ucb_matches_the_worked_example():
    """The page's example: 10 visits to the parent; 6 wins of 8 against 1 win of 2."""
    parent = Node(EMPTY, visits=10)
    known = Node(EMPTY, parent=parent, visits=8, score=6)
    rare = Node(EMPTY, parent=parent, visits=2, score=1)
    assert ucb(known, 1.4) == pytest.approx(0.75 + 1.4 * math.sqrt(math.log(10) / 8))
    assert (round(ucb(known, 1.4), 2), round(ucb(rare, 1.4), 2)) == (1.5, 2.0)
    assert ucb(known, 0) > ucb(rare, 0)


def test_each_simulation_counts_once_at_every_level():
    root, rng = Node(export.TRAP), make_rng(0)
    for n in range(1, 60):
        simulate(root, rng)
        assert root.visits == n
        assert sum(child.visits for child in root.children) == n


def test_search_finds_a_win_and_blocks_a_loss():
    assert best_move(search("XX.OO....", 200, make_rng(0))) == 2  # X wins now
    assert best_move(search("XX..O....", 400, make_rng(0))) == 2  # O has to block


def test_more_simulations_get_out_of_the_trap():
    few = [best_move(search(export.TRAP, 20, make_rng(s))) for s in range(30)]
    many = [best_move(search(export.TRAP, 600, make_rng(s))) for s in range(10)]
    assert sum(m in CORNERS for m in few) >= 6
    assert all(m in EDGES for m in many)


def test_self_play_learns_to_lose_less():
    rng, values = make_rng(0), new_values()
    before = export.losses(export.table_player(values), perfect_move, 0, games=100)
    for _ in range(5000):
        self_play_game(values, rng)
    after = export.losses(export.table_player(values), perfect_move, 0, games=100)
    assert before > 0.7
    assert after < 0.35


def test_two_headed_network_learns_from_a_search():
    torch.manual_seed(0)
    root = search(export.TRAP, 300, make_rng(0))
    shares = torch.zeros(1, 9)
    for child in root.children:
        shares[0, child.move] = child.visits / root.visits
    net, boards, results = PolicyValueNet(), encode(export.TRAP)[None], torch.tensor([0.0])
    optimizer = torch.optim.Adam(net.parameters(), lr=0.01)
    first = None
    for _ in range(60):
        logits, values = net(boards)
        assert logits.shape == (1, 9)
        assert values.shape == (1,)
        loss = alphazero_loss(logits, values, shares, results)
        first = first or loss.item()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    assert loss.item() < first
    assert logits.softmax(-1)[0, [0, 4, 8]].sum() < 0.05  # it no longer wants taken cells


def test_a_walk_that_ends_in_a_finished_game_adds_no_node():
    root, rng = Node(export.TRAP), export.BrowserRng(export.SEED)
    for _ in range(500):
        simulate(root, rng)
    size, stack = 0, [root]
    while stack:
        node = stack.pop()
        size += 1
        stack += node.children
    assert size < 501
