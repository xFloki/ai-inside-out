"""Export the data that the "Policy gradients" page shows.

    uv run python -m lessons.m10_reinforcement_learning.l02_policy_gradients.export

Writes to web/public/data/m10_reinforcement_learning/l02_policy_gradients/. Running it twice gives
identical files. Takes about half a minute on four CPU cores: it trains 60 agents.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import make_rng, seed_everything
from lessons.m10_reinforcement_learning.l02_policy_gradients import cart_pole
from lessons.m10_reinforcement_learning.l02_policy_gradients.policy_gradients import (
    METHODS,
    Training,
    play,
    train,
)

LESSON = "m10_reinforcement_learning/l02_policy_gradients"
AGENTS = 20
GAMES = 400
WINDOW = 10
KEEP = (0, 25, 50, 100, 200, 400)
SHOWN_SEED = 0  # the agent whose checkpoints the first piece plays


class BrowserRng:
    """The page's random numbers (mulberry32), so page and Python play the very same game."""

    def __init__(self, seed: int) -> None:
        self.state = seed & 0xFFFFFFFF

    def random(self) -> float:
        mask = 0xFFFFFFFF
        self.state = (self.state + 0x6D2B79F5) & mask
        t = self.state
        t = ((t ^ (t >> 15)) * (t | 1)) & mask
        t ^= (t + ((t ^ (t >> 7)) * (t | 61))) & mask
        return ((t ^ (t >> 14)) & mask) / 4294967296


def train_one(job: tuple[str, int]) -> Training:
    method, seed = job
    return train(method, make_rng(seed), GAMES, KEEP)


def checkpoints(run: Training) -> list[dict]:
    """A policy at six moments of training, with one game it plays, move by move."""
    out = []
    for game, theta in run.checkpoints.items():
        states, actions, _ = play(theta, BrowserRng(1))
        out.append({"game": game, "theta": theta, "moves": len(actions), "last_state": states[-1]})
    return out


def main() -> None:
    seed_everything(0)
    jobs = [(method, seed) for method in METHODS for seed in range(AGENTS)]
    with ProcessPoolExecutor() as pool:
        runs = dict(zip(jobs, pool.map(train_one, jobs), strict=True))

    curves, policies = [], {}
    for method, (lr, lr_critic) in METHODS.items():
        lengths = np.array([runs[method, seed].lengths for seed in range(AGENTS)])
        curves.append(
            {
                "method": method,
                "lr": lr,
                "lr_critic": lr_critic,
                "agents": AGENTS,
                "games": [WINDOW * (i + 1) for i in range(GAMES // WINDOW)],
                "moves": lengths.mean(axis=0).reshape(-1, WINDOW).mean(axis=1),
                # agents whose last 50 games average at least 475 of the 500 moves
                "solved": int((lengths[:, -50:].mean(axis=1) >= 475).sum()),
            }
        )
        policies[method] = checkpoints(runs[method, SHOWN_SEED])
    payload = {"max_steps": cart_pole.MAX_STEPS, "dt": cart_pole.DT, "policies": policies}
    print(f"wrote {write_json(LESSON, 'policies', payload, seed=SHOWN_SEED, digits=12)}")
    print(f"wrote {write_json(LESSON, 'curves', curves, seed=0, digits=4)}")


if __name__ == "__main__":
    main()
