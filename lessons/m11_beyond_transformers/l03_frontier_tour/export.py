"""Export the data that the "A tour of the frontier" page shows.

    uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.export

Writes mazes.json and accuracy.json to web/public/data/m11_beyond_transformers/l03_frontier_tour/,
from the weights that `train.py` left there. Running it twice gives identical files.
"""

from __future__ import annotations

import torch

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l03_frontier_tour.maze import make_mazes
from lessons.m11_beyond_transformers.l03_frontier_tour.recursive import LESSON, load_model, solve
from lessons.m11_beyond_transformers.l03_frontier_tour.train import (
    SIZE,
    solved_by_round,
    solved_by_route,
)

SEED = 0
SHOWN = {"small": (5, 12), "medium": (7, 24), "large": (10, 60)}  # size, rounds
TESTED = (5, 7, 10)
ROUNDS, COUNT = 60, 300
ROUTE_ROUNDS = (10, 60, 200)  # to compare short with long routes, on twice as many mazes


def build_mazes() -> dict:
    """The first three mazes of each size, with the model's answer after every round."""
    model = load_model()
    out = {}
    for name, (size, rounds) in SHOWN.items():
        mazes, routes = make_mazes(3, size, seed_everything(SEED + size))
        probs = solve(model, torch.tensor(mazes), rounds)  # (rounds, 3, side, side)
        percent = (probs * 100).round().int()
        out[name] = [
            {
                "side": 2 * size + 1,
                "maze": mazes[i].flatten(),
                "route": routes[i].flatten(),
                "answers": percent[:, i].flatten(1).tolist(),  # percent, per round and cell
            }
            for i in range(3)
        ]
    return out


def build_accuracy(count: int = COUNT) -> dict:
    model = load_model()
    return {
        "count": count,
        "trained_on": SIZE,
        "n_params": sum(p.numel() for p in model.parameters()),
        "sizes": {str(2 * n + 1): solved_by_round(model, n, ROUNDS, count) for n in TESTED},
        "by_route": {
            "rounds": ROUTE_ROUNDS,
            **solved_by_route(model, TESTED[-1], ROUTE_ROUNDS, 2 * count),
        },
    }


def main() -> None:
    for name, data in (("mazes", build_mazes()), ("accuracy", build_accuracy())):
        print(f"wrote {write_json(LESSON, name, data, seed=SEED)}")


if __name__ == "__main__":
    main()
