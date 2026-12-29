"""Message passing with a sparse matrix in PyTorch: only the links that exist are stored.

uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.with_pytorch
"""

from __future__ import annotations

import torch


# region: pytorch
def sparse_message_passing(x: torch.Tensor, edges: torch.Tensor, rounds: int) -> torch.Tensor:
    """The same averages as `message_passing`. x: (nodes, d_model), edges: (links, 2)."""
    n = len(x)
    itself = torch.arange(n).repeat(2, 1)
    links = torch.cat([edges.T, edges.T.flip(0), itself], dim=1)  # both directions, and itself
    degree = torch.bincount(links[0], minlength=n)
    each = 1 / degree[links[0]].to(x.dtype)
    share = torch.sparse_coo_tensor(links, each, (n, n), check_invariants=True)
    for _ in range(rounds):
        x = share @ x
    return x


# endregion


def main() -> None:
    n = 100_000  # a ring of nodes: the full table would need 10 billion numbers
    ring = torch.stack([torch.arange(n), (torch.arange(n) + 1) % n], dim=1)
    x = torch.zeros(n, 1)
    x[0] = 1
    after = sparse_message_passing(x, ring, rounds=3)
    print("nodes that heard from node 0 after 3 rounds:", int((after > 0).sum()))


if __name__ == "__main__":
    main()
