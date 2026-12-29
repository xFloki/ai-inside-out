"""Export the data that the "Q-learning" page shows.

    uv run python -m lessons.m10_reinforcement_learning.l01_q_learning.export

Writes to web/public/data/m10_reinforcement_learning/l01_q_learning/. Running it twice gives
identical files. Takes about 25 seconds: it trains 300 agents for the exploration chart.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import make_rng, seed_everything
from lessons.m10_reinforcement_learning.l01_q_learning.gridworld import (
    ACTIONS,
    LEVEL,
    REWARDS,
    Gridworld,
)
from lessons.m10_reinforcement_learning.l01_q_learning.q_learning import greedy_path, train

LESSON = "m10_reinforcement_learning/l01_q_learning"
SEED = 3
EPISODES = 400
ALPHA = 0.5
GAMMA = 0.9
AGENTS = 60
WINDOW = 10  # games averaged into one point of the chart

# name, starting epsilon, whether it fades to zero over the games
SETTINGS = (
    ("never explores", 0.0, False),
    ("random 10% of the time", 0.1, False),
    ("random 40% of the time", 0.4, False),
    ("always random", 1.0, False),
    ("random at first, then less and less", 1.0, True),
)


class BrowserRng:
    """The page's random numbers (mulberry32), so page and Python play the very same games."""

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
    """The run the first piece replays."""
    world = Gridworld()
    run = train(world, BrowserRng(SEED), EPISODES, 1.0, True, ALPHA, GAMMA)
    return {
        "level": LEVEL,
        "rewards": REWARDS,
        "actions": ACTIONS,
        "seed": SEED,
        "episodes": EPISODES,
        "epsilon": 1.0,
        "fade": True,
        "alpha": ALPHA,
        "gamma": GAMMA,
        "q": run.q,
        "returns": run.returns,
        "lengths": [len(actions) for actions in run.actions],
        "greedy_path": greedy_path(world, run.q),
    }


def exploration_sweep(agents: int = AGENTS) -> list[dict]:
    """Many agents per setting: what they earn while they learn, and what they end up doing."""
    world = Gridworld()
    rows = []
    for name, epsilon, fade in SETTINGS:
        returns, known, opened = [], [], 0
        for seed in range(agents):
            run = train(world, make_rng(seed), EPISODES, epsilon, fade, ALPHA, GAMMA)
            returns.append(run.returns)
            opened += REWARDS["C"] in run.returns
            if world.tile(greedy_path(world, run.q)[-1]) == "C":
                known.append(np.mean(run.returns[-50:]))
        curve = np.mean(returns, axis=0).reshape(-1, WINDOW).mean(axis=1)
        rows.append(
            {
                "name": name,
                "epsilon": epsilon,
                "fade": fade,
                "agents": agents,
                "games": [WINDOW * (i + 1) for i in range(len(curve))],
                "curve": curve,
                "found_big_chest": len(known),
                "opened_it_at_least_once": opened,
                # what the agents that know the way really earn in their last 50 games
                "earned_by_those": np.mean(known),
            }
        )
    return rows


def main() -> None:
    seed_everything(SEED)
    print(f"wrote {write_json(LESSON, 'run', star_run(), seed=SEED, digits=9)}")
    print(f"wrote {write_json(LESSON, 'exploration', exploration_sweep(), seed=0, digits=3)}")


if __name__ == "__main__":
    main()
