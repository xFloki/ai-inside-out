"""Learning by playing yourself, and handing what you learned to the search."""

from __future__ import annotations

from collections import defaultdict

from lessons.m10_reinforcement_learning.l03_search_and_self_play.mcts import rollout
from lessons.m10_reinforcement_learning.l03_search_and_self_play.tic_tac_toe import (
    EMPTY,
    legal_moves,
    play,
    random_move,
    to_move,
    winner,
)

Values = dict[str, float]  # position -> how good it is for the player who moved into it


def pick(values: Values, board: str, rng) -> int:
    """The move into the best position. Ties are broken at random."""
    moves = legal_moves(board)
    scores = [values.get(play(board, move), 0.5) for move in moves]
    best = [m for m, s in zip(moves, scores, strict=True) if s == max(scores)]
    return best[int(rng.random() * len(best))]


# region: self_play
def self_play_game(values: Values, rng, epsilon: float = 0.1, alpha: float = 0.1) -> None:
    """One player takes both sides, then corrects the value of every position it went through."""
    board, seen = EMPTY, []
    while (result := winner(board)) is None:
        explore = rng.random() < epsilon
        move = random_move(board, rng) if explore else pick(values, board, rng)
        board = play(board, move)
        seen.append(board)
    for position in seen:
        mover = "O" if to_move(position) == "X" else "X"
        outcome = 0.5 if result == "draw" else float(result == mover)
        values[position] += alpha * (outcome - values[position])


# endregion


def new_values() -> Values:
    """Before the first game every position counts as a draw."""
    return defaultdict(lambda: 0.5)


# region: learned
def learned_evaluation(values: Values):
    """Replaces the random rollout: ask the table instead of playing the game to the end."""

    def evaluate(board: str, player: str, rng) -> float:
        if winner(board) is not None:
            return rollout(board, player, rng)  # the game is over: the true result
        return values.get(board, 0.5)

    return evaluate


# endregion
