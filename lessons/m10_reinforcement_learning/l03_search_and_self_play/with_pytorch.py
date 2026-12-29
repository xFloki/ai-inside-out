"""The network that replaces the table and the random games in AlphaZero, in miniature."""

from __future__ import annotations

import torch
from torch import nn
from torch.nn import functional as F


def encode(board: str) -> torch.Tensor:
    """The board as the player to move sees it: my cells, then the other player's. (18,)"""
    me = "X" if board.count("X") == board.count("O") else "O"
    mine = [float(cell == me) for cell in board]
    theirs = [float(cell not in (me, ".")) for cell in board]
    return torch.tensor(mine + theirs)


# region: network
class PolicyValueNet(nn.Module):
    """One body, two answers: which moves look good, and who is winning."""

    def __init__(self, hidden: int = 64) -> None:
        super().__init__()
        self.body = nn.Sequential(
            nn.Linear(18, hidden), nn.ReLU(), nn.Linear(hidden, hidden), nn.ReLU()
        )
        self.policy = nn.Linear(hidden, 9)
        self.value = nn.Linear(hidden, 1)

    def forward(self, boards: torch.Tensor):  # (batch, 18)
        h = self.body(boards)
        return self.policy(h), torch.tanh(self.value(h)).squeeze(-1)  # (batch, 9), (batch,)


# endregion


# region: loss
def alphazero_loss(logits, values, visit_shares, results) -> torch.Tensor:
    """Copy the search (its visit shares) and predict the result.

    results: 1 win, 0 draw, -1 loss, for the player to move.
    """
    policy_loss = F.cross_entropy(logits, visit_shares)
    value_loss = F.mse_loss(values, results)
    return policy_loss + value_loss


# endregion
