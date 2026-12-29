"""Tic-tac-toe, and a player that never makes a mistake to test the others against."""

from __future__ import annotations

from functools import cache

# region: game
# A board is a string of 9 cells, read row by row: "X", "O" or "." for empty. X starts.
EMPTY = "." * 9
LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))


def to_move(board: str) -> str:
    return "X" if board.count("X") == board.count("O") else "O"


def legal_moves(board: str) -> list[int]:
    return [i for i, cell in enumerate(board) if cell == "."]


def play(board: str, move: int) -> str:
    return board[:move] + to_move(board) + board[move + 1 :]


def winner(board: str) -> str | None:
    """'X' or 'O' if somebody has three in a row, 'draw' if the board is full, None otherwise."""
    for a, b, c in LINES:
        if board[a] != "." and board[a] == board[b] == board[c]:
            return board[a]
    return None if "." in board else "draw"


# endregion


# region: perfect
@cache
def perfect_value(board: str) -> int:
    """1 if the player to move wins against any defense, 0 for a draw, -1 for a loss."""
    result = winner(board)
    if result is not None:
        return 0 if result == "draw" else -1  # the other player just made three in a row
    return max(-perfect_value(play(board, move)) for move in legal_moves(board))


# endregion


def perfect_move(board: str, rng) -> int:
    """One of the best moves, chosen at random."""
    best = perfect_value(board)
    moves = [m for m in legal_moves(board) if -perfect_value(play(board, m)) == best]
    return moves[int(rng.random() * len(moves))]


def random_move(board: str, rng) -> int:
    moves = legal_moves(board)
    return moves[int(rng.random() * len(moves))]


def play_game(player_x, player_o, rng) -> str:
    """Each player is a function (board, rng) -> move. Returns 'X', 'O' or 'draw'."""
    board = EMPTY
    while (result := winner(board)) is None:
        player = player_x if to_move(board) == "X" else player_o
        board = play(board, player(board, rng))
    return result
