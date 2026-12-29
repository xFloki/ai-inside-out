"""Message passing, the idea behind graph neural networks, in one function.

uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.graph
"""

from __future__ import annotations

import numpy as np


# region: messages
def message_passing(x: np.ndarray, edges: np.ndarray, rounds: int) -> np.ndarray:
    """Every node averages its neighbors with itself, `rounds` times. x: (nodes, d_model)."""
    neighbors = np.eye(len(x))
    neighbors[edges[:, 0], edges[:, 1]] = 1
    neighbors[edges[:, 1], edges[:, 0]] = 1
    share = neighbors / neighbors.sum(axis=1, keepdims=True)
    for _ in range(rounds):
        x = share @ x  # a real network also multiplies by trained weights here
    return x


# endregion


def main() -> None:
    chain = np.array([[0, 1], [1, 2], [2, 3]])
    x = np.array([[1.0], [0.0], [0.0], [0.0]])
    for rounds in range(4):
        print(f"after {rounds} rounds:", np.round(message_passing(x, chain, rounds)[:, 0], 2))


if __name__ == "__main__":
    main()
