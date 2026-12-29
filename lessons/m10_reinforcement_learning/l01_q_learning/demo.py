"""Watch the agent learn in your terminal.

uv run python -m lessons.m10_reinforcement_learning.l01_q_learning.demo
"""

from __future__ import annotations

from lessons.m10_reinforcement_learning.l01_q_learning.export import BrowserRng
from lessons.m10_reinforcement_learning.l01_q_learning.gridworld import Gridworld
from lessons.m10_reinforcement_learning.l01_q_learning.q_learning import greedy_path, train

ARROWS = "^>v<"


def policy_map(world: Gridworld, q) -> str:
    """The level with the best action drawn in every cell the agent has learned about."""
    lines = []
    for r, row in enumerate(world.level):
        cells = [
            ARROWS[int(q[r * world.n_cols + c].argmax())]
            if tile in ".S" and q[r * world.n_cols + c].any()
            else tile
            for c, tile in enumerate(row)
        ]
        lines.append("  " + " ".join(cells))
    return "\n".join(lines)


def main() -> None:
    world = Gridworld()
    print("The level:")
    print("\n".join("  " + " ".join(row) for row in world.level))
    run = train(world, BrowserRng(3))
    print("\n   games  average reward  average moves")
    for lo in range(0, 400, 50):
        rewards = run.returns[lo : lo + 50]
        moves = [len(a) for a in run.actions[lo : lo + 50]]
        print(f"{lo + 1:>4}-{lo + 50:<4}{sum(rewards) / 50:>14.2f}{sum(moves) / 50:>15.1f}")
    path = greedy_path(world, run.q)
    print(f"\nWhat it learned (value of the start cell: {run.q[world.start].max():.2f}):")
    print(policy_map(world, run.q))
    if world.tile(path[-1]) in "cC":
        print(f"\nIt walks {len(path) - 1} moves and opens chest '{world.tile(path[-1])}'.")
    else:
        print("\nIts best route never reaches a chest.")


if __name__ == "__main__":
    main()
