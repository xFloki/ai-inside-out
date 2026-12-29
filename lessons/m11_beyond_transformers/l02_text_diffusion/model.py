"""One small transformer, used in two ways: left to right, and as a masked-diffusion model.

The two models have the same layers and the same number of parameters. The only difference in the
network is the attention mask: the left-to-right model may not look ahead, the diffusion model
sees the whole line. How they are trained and sampled is in `diffusion.py`.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

from lessons.m11_beyond_transformers.l02_text_diffusion.sentences import LENGTH, VOCAB

D_MODEL, N_LAYER, N_HEAD = 64, 3, 4


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm1, self.norm2 = nn.LayerNorm(D_MODEL), nn.LayerNorm(D_MODEL)
        self.qkv = nn.Linear(D_MODEL, 3 * D_MODEL)
        self.out = nn.Linear(D_MODEL, D_MODEL)
        self.up, self.down = nn.Linear(D_MODEL, 4 * D_MODEL), nn.Linear(4 * D_MODEL, D_MODEL)

    def forward(self, x: torch.Tensor, causal: bool) -> torch.Tensor:
        b, t, d = x.shape
        q, k, v = self.qkv(self.norm1(x)).view(b, t, 3, N_HEAD, d // N_HEAD).unbind(2)
        q, k, v = (m.transpose(1, 2) for m in (q, k, v))  # (B, heads, T, d_head)
        attended = F.scaled_dot_product_attention(q, k, v, is_causal=causal)
        x = x + self.out(attended.transpose(1, 2).reshape(b, t, d))
        return x + self.down(F.relu(self.up(self.norm2(x))))


class TinyTransformer(nn.Module):
    """Characters in, logits for every position out: (B, T) -> (B, T, VOCAB)."""

    def __init__(self, causal: bool):
        super().__init__()
        self.causal = causal
        self.embed = nn.Embedding(VOCAB, D_MODEL)
        self.positions = nn.Parameter(torch.randn(LENGTH, D_MODEL) * 0.02)
        self.blocks = nn.ModuleList(Block() for _ in range(N_LAYER))
        self.norm = nn.LayerNorm(D_MODEL)
        self.unembed = nn.Linear(D_MODEL, VOCAB)

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        x = self.embed(tokens) + self.positions[: tokens.shape[1]]
        for block in self.blocks:
            x = block(x, self.causal)
        return self.unembed(self.norm(x))
