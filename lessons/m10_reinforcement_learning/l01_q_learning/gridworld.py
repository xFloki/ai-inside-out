"""The level the agent plays: a small dungeon seen from above.

A gridworld is the simplest game that still has everything reinforcement learning needs: places
to be (states), moves to make (actions), and points at the end (rewards).
"""

from __future__ import annotations

from dataclasses import dataclass

# region: level
# S start  # wall  L lava  c, C chests
LEVEL = (
    "S#L.....",
    "....cL..",
    "..#....#",
    "......#L",
    ".....C#L",
)
REWARDS = {"c": 1.0, "C": 10.0, "L": -5.0}
ACTIONS = ("up", "right", "down", "left")
MOVES = ((-1, 0), (0, 1), (1, 0), (0, -1))  # row, column
# endregion


@dataclass(frozen=True)
class Gridworld:
    """A level, with its cells numbered row by row: cell (r, c) is state r * n_cols + c."""

    level: tuple[str, ...] = LEVEL

    @property
    def n_cols(self) -> int:
        return len(self.level[0])

    @property
    def n_states(self) -> int:
        return len(self.level) * self.n_cols

    @property
    def start(self) -> int:
        return "".join(self.level).index("S")

    def tile(self, state: int) -> str:
        return self.level[state // self.n_cols][state % self.n_cols]

    # region: step
    def step(self, state: int, action: int) -> tuple[int, float, bool]:
        """Play one move. Returns the next state, the reward, and whether the game is over."""
        row, col = divmod(state, self.n_cols)
        d_row, d_col = MOVES[action]
        new_row, new_col = row + d_row, col + d_col
        inside = 0 <= new_row < len(self.level) and 0 <= new_col < self.n_cols
        if not inside or self.level[new_row][new_col] == "#":
            return state, 0.0, False  # bumped into a wall: stay where you are
        next_state = new_row * self.n_cols + new_col
        reward = REWARDS.get(self.tile(next_state), 0.0)
        return next_state, reward, reward != 0.0

    # endregion
