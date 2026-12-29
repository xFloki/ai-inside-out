"""Train the recursive model on small mazes, then test it on bigger ones.

    uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.train

About five minutes on 2 CPU cores. The trained weights are committed.
"""

from __future__ import annotations

import time

import torch
import torch.nn.functional as F

from lessons.common.export import write_tensors
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l03_frontier_tour.maze import make_mazes
from lessons.m11_beyond_transformers.l03_frontier_tour.recursive import (
    LESSON,
    RecursiveModel,
    solve,
)

SEED, SIZE, N_TRAIN = 0, 5, 4000
STEPS, BATCH, LEARNING_RATE = 2000, 64, 4e-3
MAX_ROUNDS, GRADED = 10, 3


def train(steps: int = STEPS) -> RecursiveModel:
    rng = seed_everything(SEED)
    mazes, routes = (torch.tensor(a) for a in make_mazes(N_TRAIN, SIZE, rng))
    model = RecursiveModel()
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, LEARNING_RATE, total_steps=steps)
    for step in range(steps):
        pick = torch.randint(N_TRAIN, (BATCH,))
        rounds = int(rng.integers(GRADED, MAX_ROUNDS + 1))
        # Only the last rounds are graded: early answers are allowed to be wrong.
        answers = torch.stack(model(mazes[pick], rounds)[-GRADED:])
        target = routes[pick].float().expand_as(answers)
        loss = F.binary_cross_entropy_with_logits(answers, target)
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        schedule.step()
        if step % 250 == 0:
            print(f"  step {step:4d}  loss {loss.item():.4f}", flush=True)
    return model.eval()


def solved_by_round(model: RecursiveModel, n: int, rounds: int, count: int = 300) -> list[float]:
    """Share of new mazes of size n with every cell right, after each round."""
    mazes, routes = make_mazes(count, n, seed_everything(100 + n))
    answers = solve(model, torch.tensor(mazes), rounds) > 0.5
    right = (answers == torch.tensor(routes)).flatten(2).all(-1)  # (rounds, count)
    return right.float().mean(-1).tolist()


def solved_by_route(model: RecursiveModel, n: int, rounds: tuple[int, ...], count: int) -> dict:
    """The same share for short and for long routes, at a few chosen rounds."""
    mazes, routes = make_mazes(count, n, seed_everything(123))
    answers = solve(model, torch.tensor(mazes), max(rounds)) > 0.5
    right = (answers == torch.tensor(routes)).flatten(2).all(-1)
    length = torch.tensor(routes).flatten(1).sum(1)  # cells of the route
    groups = {"all": length > 0, "up to 20 cells": length <= 20, "over 60 cells": length > 60}
    return {
        name: {
            "mazes": int(chosen.sum()),
            "solved": [right[r - 1][chosen].float().mean().item() for r in rounds],
        }
        for name, chosen in groups.items()
    }


def main() -> None:
    start = time.time()
    model = train()
    write_tensors(LESSON, "weights", model.state_dict(), seed=SEED)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"{n_params} parameters, {time.time() - start:.0f} s")
    for n in (5, 7, 10, 15):
        shares = solved_by_round(model, n, 60, 100)
        print(n, [f"{shares[r - 1]:.0%}" for r in (1, 2, 4, 8, 16, 30, 60)], flush=True)


if __name__ == "__main__":
    main()
