"""A minimal state-space layer, with and without the "selective" part that makes it Mamba.

    uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.ssm

The layer reads one token at a time and keeps a state of fixed size. Nothing else is stored, so
the memory it needs does not depend on how much it has read. Real Mamba adds a gate, a short
convolution and a parallel scan around this loop; the loop is the idea.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything


# region: layer
class StateSpaceLayer(nn.Module):
    """x: (B, T, d_model) -> y: (B, T, d_model), carrying a state of (B, d_model, n_state)."""

    def __init__(self, d_model: int, n_state: int, selective: bool):
        super().__init__()
        self.selective = selective
        # Decay rates, always positive: slow (1) to fast (n_state). `keep` adds the minus sign.
        self.log_rate = nn.Parameter(torch.arange(1.0, n_state + 1).log().repeat(d_model, 1))
        # Three quantities control the memory. A selective layer computes them from the token
        # it is reading; a plain one learns a single constant setting for all tokens.
        self.sizes = (d_model, n_state, n_state)
        if selective:
            self.control = nn.Linear(d_model, sum(self.sizes))
        else:
            self.control = nn.Parameter(torch.randn(sum(self.sizes)) * d_model**-0.5)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        settings = self.control(x) if self.selective else self.control.expand(*x.shape[:2], -1)
        step, write, read = settings.split(self.sizes, dim=-1)
        step = F.softplus(step)[..., None]  # (B, T, d_model, 1): how far to move the clock
        keep = torch.exp(-step * self.log_rate.exp())  # (B, T, d_model, n_state), 0 to 1
        new = (1 - keep) * write[..., None, :] * x[..., None]  # what this token would add

        state = torch.zeros_like(keep[:, 0])  # (B, d_model, n_state): all the memory there is
        outputs = []
        for t in range(x.shape[1]):
            state = keep[:, t] * state + new[:, t]
            outputs.append((state * read[:, t, None]).sum(-1))  # (B, d_model)
        return torch.stack(outputs, dim=1), keep


# endregion


# region: memory
def cache_numbers(n_tokens: int, n_kv_head: int, d_head: int) -> int:
    """An attention layer keeps a key and a value for every token."""
    return 2 * n_kv_head * d_head * n_tokens


def state_numbers(d_model: int, n_state: int, expand: int = 2) -> int:
    """A Mamba-2 layer keeps one state, whatever the length of the text."""
    return expand * d_model * n_state


def model_gigabytes(n_tokens: int, n_attention: int, n_ssm: int) -> float:
    """Memory of a whole model that mixes both kinds of layer, at 2 bytes per number."""
    attention = n_attention * cache_numbers(n_tokens, SHAPE["n_kv_head"], SHAPE["d_head"])
    ssm = n_ssm * state_numbers(SHAPE["d_model"], SHAPE["n_state"])
    return 2 * (attention + ssm) / 1e9


# endregion

# A made-up but ordinary mid-size model, used for every memory number of the lesson.
SHAPE = {"n_layer": 48, "d_model": 4096, "n_kv_head": 8, "d_head": 128, "n_state": 128}
# How many of the 48 layers are attention. 1 in 4 is the ratio of Qwen3-Next and Kimi Linear.
MIXES = {"All attention": 48, "1 in 4 attention": 12, "1 in 8 attention": 6, "All state-space": 0}


def main() -> None:
    seed_everything(0)
    layer = StateSpaceLayer(d_model=8, n_state=4, selective=True)
    y, keep = layer(torch.randn(1, 1000, 8))
    print("input of 1000 tokens, output", tuple(y.shape), "and a state of", keep[0, 0].numel())
    for name, n_attention in MIXES.items():
        sizes = [
            model_gigabytes(n, n_attention, SHAPE["n_layer"] - n_attention)
            for n in (1_000, 32_000, 1_000_000)
        ]
        print(f"{name:18s}", "  ".join(f"{gb:8.2f} GB" for gb in sizes))


if __name__ == "__main__":
    main()
