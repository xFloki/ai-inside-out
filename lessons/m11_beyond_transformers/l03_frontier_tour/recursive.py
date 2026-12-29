"""A tiny recursive model: one small network, applied to its own answer again and again.

    uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.recursive

It has the shape of the Tiny Recursive Model (Jolicoeur-Martineau, 2025) with a much smaller
network inside, and it marks the route out of a maze. The demo loads the weights that `train.py`
wrote and solves one maze.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.export import read_tensors
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l03_frontier_tour.maze import draw, make_mazes

LESSON = "m11_beyond_transformers/l03_frontier_tour"
CHANNELS, THINK = 24, 2


# region: model
class RecursiveModel(nn.Module):
    """x is the maze, y the current answer, z a scratchpad. One network updates both."""

    def __init__(self):
        super().__init__()
        self.embed = nn.Embedding(4, CHANNELS)  # floor, wall, start, exit
        self.see = nn.Conv2d(CHANNELS, CHANNELS, 3, padding=1)  # each cell looks one cell around
        self.think = nn.Conv2d(CHANNELS, CHANNELS, 1)
        self.norm = nn.GroupNorm(1, CHANNELS)
        self.read_out = nn.Conv2d(CHANNELS, 1, 1)

    def network(self, h: torch.Tensor) -> torch.Tensor:
        return self.norm(h + self.think(F.relu(self.see(h))))

    def improve(self, x: torch.Tensor, y: torch.Tensor, z: torch.Tensor):
        """One round: think about the maze and the answer so far, then rewrite the answer."""
        for _ in range(THINK):
            z = self.network(x + y + z)
        return self.network(y + z), z

    def forward(self, maze: torch.Tensor, rounds: int) -> list[torch.Tensor]:
        x = self.embed(maze).permute(0, 3, 1, 2)  # (B, channels, side, side)
        y, z = torch.zeros_like(x), torch.zeros_like(x)
        answers = []
        for _ in range(rounds):
            y, z = self.improve(x, y, z)
            answers.append(self.read_out(y)[:, 0])  # (B, side, side): route or not, per cell
        return answers


# endregion


@torch.no_grad()
def solve(model: RecursiveModel, maze: torch.Tensor, rounds: int) -> torch.Tensor:
    """The probability that each cell is on the route, after every round: (rounds, B, side, side)."""
    return torch.stack(model(maze, rounds)).sigmoid()


def load_model() -> RecursiveModel:
    model = RecursiveModel()
    weights = read_tensors(LESSON, "weights")
    model.load_state_dict({k: torch.tensor(v) for k, v in weights.items()})
    return model.eval()


def main() -> None:
    rng = seed_everything(1)
    mazes, routes = make_mazes(1, 7, rng)
    answers = solve(load_model(), torch.tensor(mazes), 12)[:, 0].numpy() > 0.5
    for number in (1, 4, 12):
        wrong = int((answers[number - 1] != routes[0]).sum())
        print(f"after round {number}: {wrong} cells wrong")
        print(draw(mazes[0], answers[number - 1]))


if __name__ == "__main__":
    main()
