"""Watch the search fall for a trap and climb out of it, in your terminal.

uv run python -m lessons.m10_reinforcement_learning.l03_search_and_self_play.demo
"""

from __future__ import annotations

from lessons.common.browser_rng import BrowserRng
from lessons.m10_reinforcement_learning.l03_search_and_self_play.export import (
    SEED,
    TRAP,
)
from lessons.m10_reinforcement_learning.l03_search_and_self_play.mcts import (
    Node,
    best_move,
    simulate,
)

NAMES = {1: "top edge", 2: "corner", 3: "left edge", 5: "right edge", 6: "corner", 7: "bottom edge"}


def main() -> None:
    print("O to move. Both free corners lose, all four edges hold the draw.\n")
    print("\n".join("  " + " ".join(TRAP[r : r + 3]) for r in (0, 3, 6)))
    print(f"\nsimulations{'visits per free cell (1 2 3 5 6 7)':>38}{'choice':>14}")
    root, rng = Node(TRAP), BrowserRng(SEED)
    for n in range(1, 501):
        simulate(root, rng)
        if n in (10, 20, 40, 80, 150, 300, 500):
            visits = {child.move: child.visits for child in root.children}
            row = "".join(f"{visits.get(m, 0):>6}" for m in NAMES)
            print(f"{n:>11}{row:>38}{NAMES[best_move(root)]:>14}")


if __name__ == "__main__":
    main()
