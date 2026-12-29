"""Monte Carlo tree search from scratch.

The search knows the rules and nothing else. It grows a tree of positions, at most one
node per simulation, and spends more simulations on the moves that have turned out well.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from lessons.m10_reinforcement_learning.l03_search_and_self_play.tic_tac_toe import (
    legal_moves,
    play,
    random_move,
    to_move,
    winner,
)


# region: node
@dataclass
class Node:
    """A position in the tree. Its score belongs to the player who moved INTO it."""

    board: str
    move: int | None = None
    parent: Node | None = None
    children: list[Node] = field(default_factory=list)
    visits: int = 0
    score: float = 0.0  # a win counts 1, a draw 0.5, a loss 0

    def untried(self) -> list[int]:
        tried = {child.move for child in self.children}
        return [] if winner(self.board) else [m for m in legal_moves(self.board) if m not in tried]


# endregion


# region: ucb
def ucb(child: Node, c: float) -> float:
    """How good the move looks, plus a bonus for moves that have been tried little."""
    average = child.score / child.visits
    bonus = c * math.sqrt(math.log(child.parent.visits) / child.visits)
    return average + bonus


# endregion


# region: rollout
def rollout(board: str, player: str, rng) -> float:
    """Finish the game with random moves. Returns 1, 0.5 or 0 for the given player."""
    while (result := winner(board)) is None:
        board = play(board, random_move(board, rng))
    return 0.5 if result == "draw" else float(result == player)


# endregion


# region: simulate
def simulate(root: Node, rng, c: float = 1.4, evaluate: Callable = rollout) -> Node:
    """One simulation: select, expand, evaluate, back up. Returns the node it added."""
    node = root
    while not node.untried() and node.children:  # 1. walk down to the edge of the tree
        node = max(node.children, key=lambda child: ucb(child, c))

    if moves := node.untried():  # 2. add one new position
        move = moves[int(rng.random() * len(moves))]
        child = Node(play(node.board, move), move, parent=node)
        node.children.append(child)
        node = child

    mover = "O" if to_move(node.board) == "X" else "X"
    value = evaluate(node.board, mover, rng)  # 3. how does it end from here?

    leaf = node
    while node is not None:  # 4. tell every position on the way back
        node.visits += 1
        node.score += value
        value = 1 - value  # good for one player is bad for the other
        node = node.parent
    return leaf


# endregion


# region: search
def search(board: str, simulations: int, rng, c: float = 1.4, evaluate=rollout) -> Node:
    root = Node(board)
    for _ in range(simulations):
        simulate(root, rng, c, evaluate)
    return root


def best_move(root: Node) -> int:
    """The move that got the most attention, not the one with the highest average."""
    return max(root.children, key=lambda child: child.visits).move


# endregion
