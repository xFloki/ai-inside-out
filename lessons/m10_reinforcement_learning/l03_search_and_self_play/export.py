"""Export the data that the "Search and self-play" page shows.

    uv run python -m lessons.m10_reinforcement_learning.l03_search_and_self_play.export

Writes to web/public/data/m10_reinforcement_learning/l03_search_and_self_play/. Running it twice
gives identical files. Takes about 40 seconds on four CPU cores.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import make_rng, seed_everything
from lessons.m10_reinforcement_learning.l03_search_and_self_play.mcts import (
    Node,
    best_move,
    rollout,
    search,
    simulate,
)
from lessons.m10_reinforcement_learning.l03_search_and_self_play.self_play import (
    Values,
    learned_evaluation,
    new_values,
    pick,
    self_play_game,
)
from lessons.m10_reinforcement_learning.l03_search_and_self_play.tic_tac_toe import (
    legal_moves,
    perfect_move,
    perfect_value,
    play,
    play_game,
    random_move,
)

LESSON = "m10_reinforcement_learning/l03_search_and_self_play"
TRAP = "X...O...X"  # O to move: both free corners lose, all four edges hold the draw
SIMULATIONS = 500
SEED = 29
C = 1.4
RUNS = 8  # tables trained from scratch, each with its own seed
CHECKPOINTS = (0, 100, 300, 1000, 3000, 10000, 20000)
BUDGETS = (10, 30, 100, 300)
GAMES = 200  # test games per run


class BrowserRng:
    """The page's random numbers (mulberry32), so page and Python grow the very same tree."""

    def __init__(self, seed: int) -> None:
        self.state = seed & 0xFFFFFFFF

    def random(self) -> float:
        mask = 0xFFFFFFFF
        self.state = (self.state + 0x6D2B79F5) & mask
        t = self.state
        t = ((t ^ (t >> 15)) * (t | 1)) & mask
        t ^= (t + ((t ^ (t >> 7)) * (t | 61))) & mask
        return ((t ^ (t >> 14)) & mask) / 4294967296


def star_run() -> dict:
    """The search the first piece shows, summarized so the page can check its own copy."""
    root, rng, added = Node(TRAP), BrowserRng(SEED), []
    for _ in range(SIMULATIONS):
        added.append(simulate(root, rng, C).board)
    return {
        "board": TRAP,
        "simulations": SIMULATIONS,
        "seed": SEED,
        "c": C,
        "added": added,
        "moves": [
            {"move": c.move, "visits": c.visits, "average": c.score / c.visits}
            for c in sorted(root.children, key=lambda child: child.move)
        ],
        "truth": {str(m): -perfect_value(play(TRAP, m)) for m in legal_moves(TRAP)},
    }


def trap_share(simulations: int, runs: int = 200) -> float:
    """How often the search ends up choosing a losing corner in the trap position."""
    picks = [best_move(search(TRAP, simulations, make_rng(s), C)) for s in range(runs)]
    return float(np.mean([perfect_value(play(TRAP, m)) == 1 for m in picks]))


def losses(player, opponent, seed: int, games: int = GAMES) -> float:
    """Share of games the player loses, taking turns to start."""
    rng, lost = make_rng(1000 + seed), 0
    for game in range(games):
        if game % 2:
            lost += play_game(player, opponent, rng) == "O"
        else:
            lost += play_game(opponent, player, rng) == "X"
    return lost / games


def table_player(values: Values):
    return lambda board, rng: pick(values, board, rng)


def search_player(simulations: int, evaluate):
    return lambda board, rng: best_move(search(board, simulations, rng, C, evaluate))


def filled(values: Values):
    """The learned values, with the true value for every position that self-play never saw."""
    learned = learned_evaluation(values)

    def evaluate(board: str, player: str, rng) -> float:
        # perfect_value speaks for the player to move; the search asks for the one who just moved
        return learned(board, player, rng) if board in values else (1 - perfect_value(board)) / 2

    return evaluate


def one_run(seed: int) -> dict:
    """Train one table by self-play, testing it on the way, then lend it to the search."""
    rng, values = make_rng(seed), new_values()
    against_perfect, against_random = [], []
    for game in range(CHECKPOINTS[-1] + 1):
        if game in CHECKPOINTS:
            player = table_player(values)
            against_perfect.append(losses(player, perfect_move, seed))
            against_random.append(losses(player, random_move, seed))
        self_play_game(values, rng)
    learned = learned_evaluation(values)
    return {
        "perfect": against_perfect,
        "random": against_random,
        "rollouts": [losses(search_player(n, rollout), perfect_move, seed) for n in BUDGETS],
        "learned": [losses(search_player(n, learned), perfect_move, seed) for n in BUDGETS],
        "filled": [losses(search_player(BUDGETS[-1], filled(values)), perfect_move, seed)],
    }


def main() -> None:
    seed_everything(0)
    with ProcessPoolExecutor() as pool:
        runs = list(pool.map(one_run, range(RUNS)))
        trap_budgets = (10, 30, 100, 300, 1000)
        trap = list(pool.map(trap_share, trap_budgets))

    def average(key: str) -> list[float]:
        return np.mean([run[key] for run in runs], axis=0).tolist()

    print(f"wrote {write_json(LESSON, 'tree', star_run(), seed=SEED, digits=9)}")
    self_play = {
        "runs": RUNS,
        "test_games": GAMES,
        "games": CHECKPOINTS,
        "lost_to_perfect": average("perfect"),
        "lost_to_random": average("random"),
        "budgets": BUDGETS,
        "search_with_rollouts": average("rollouts"),
        "search_with_table": average("learned"),
        "search_with_unseen_filled_in": average("filled")[0],
        "trap": {"simulations": trap_budgets, "chose_a_losing_corner": trap},
    }
    print(f"wrote {write_json(LESSON, 'self_play', self_play, seed=0, digits=4)}")


if __name__ == "__main__":
    main()
