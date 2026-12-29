"""A transformer block in PyTorch, written from its parts.

A block does two things to the stream of vectors that flows through the model:
attention moves information between tokens, then a small MLP works on every
token on its own. Each part reads a normalized copy of the stream and adds its
result back, so the stream itself is never overwritten.

Run the demo from the repository root:

    uv run python -m lessons.m04_transformer.l04_transformer_block.transformer_block
"""

from __future__ import annotations

import math

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything


# region: layer_norm
class LayerNorm(nn.Module):
    """Rescale every token's vector to mean 0 and variance 1, then apply a learned gain and bias."""

    def __init__(self, d_model: int, eps: float = 1e-5):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(d_model))
        self.bias = nn.Parameter(torch.zeros(d_model))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # (..., d_model)
        mean = x.mean(dim=-1, keepdim=True)
        variance = x.var(dim=-1, keepdim=True, unbiased=False)
        return self.weight * (x - mean) / torch.sqrt(variance + self.eps) + self.bias


# endregion


# region: attention
class Attention(nn.Module):
    """Multi-head attention. With ``context`` it reads from another sequence (cross-attention)."""

    def __init__(self, d_model: int, n_head: int):
        super().__init__()
        assert d_model % n_head == 0
        self.n_head = n_head
        self.qkv = nn.Linear(d_model, 3 * d_model)  # W_Q, W_K and W_V stored in one matrix
        self.proj = nn.Linear(d_model, d_model)  # W_O

    def forward(
        self, x: torch.Tensor, context: torch.Tensor | None = None, causal: bool = False
    ) -> torch.Tensor:
        source = x if context is None else context  # where keys and values come from
        d_model = x.shape[-1]
        w_q, w_k, w_v = self.qkv.weight.split(d_model, dim=0)
        b_q, b_k, b_v = self.qkv.bias.split(d_model, dim=0)
        q = self.split_heads(F.linear(x, w_q, b_q))  # (B, n_head, T, d_head)
        k = self.split_heads(F.linear(source, w_k, b_k))  # (B, n_head, S, d_head)
        v = self.split_heads(F.linear(source, w_v, b_v))  # (B, n_head, S, d_head)

        scores = q @ k.transpose(-2, -1) / math.sqrt(q.shape[-1])  # (B, n_head, T, S)
        if causal:
            n_tokens = x.shape[1]
            future = torch.triu(torch.ones(n_tokens, n_tokens, dtype=torch.bool), diagonal=1)
            scores = scores.masked_fill(future, float("-inf"))
        weights = F.softmax(scores, dim=-1)
        out = weights @ v  # (B, n_head, T, d_head)
        out = out.transpose(1, 2).reshape(x.shape)  # (B, T, d_model) heads glued back together
        return self.proj(out)

    def split_heads(self, t: torch.Tensor) -> torch.Tensor:
        batch, n_tokens, d_model = t.shape
        return t.view(batch, n_tokens, self.n_head, d_model // self.n_head).transpose(1, 2)


# endregion


# region: mlp
class MLP(nn.Module):
    """Two linear layers with a non-linearity between them, applied to every token separately."""

    def __init__(self, d_model: int):
        super().__init__()
        self.fc = nn.Linear(d_model, 4 * d_model)  # widen
        self.proj = nn.Linear(4 * d_model, d_model)  # and come back

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # (B, T, d_model)
        return self.proj(F.gelu(self.fc(x), approximate="tanh"))


# endregion


# region: block
class Block(nn.Module):
    """One transformer block (pre-norm). ``causal=True`` is a GPT block, ``False`` an encoder block."""

    def __init__(self, d_model: int, n_head: int, causal: bool = True):
        super().__init__()
        self.causal = causal
        self.ln_1 = LayerNorm(d_model)
        self.attn = Attention(d_model, n_head)
        self.ln_2 = LayerNorm(d_model)
        self.mlp = MLP(d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # (B, T, d_model) in and out
        x = x + self.attn(self.ln_1(x), causal=self.causal)  # tokens exchange information
        x = x + self.mlp(self.ln_2(x))  # each token digests what it got
        return x


# endregion


# region: writes
def block_writes(block: Block, x: torch.Tensor) -> dict[str, torch.Tensor]:
    """Run a block and keep what each part added to the stream."""
    attn_write = block.attn(block.ln_1(x), causal=block.causal)
    after_attn = x + attn_write
    mlp_write = block.mlp(block.ln_2(after_attn))
    return {"attn": attn_write, "mlp": mlp_write, "out": after_attn + mlp_write}


# endregion


# region: cross_block
class CrossBlock(nn.Module):
    """A decoder block of an encoder-decoder model (T5, the original transformer).

    Like ``Block`` with one more step in the middle: attention that reads the encoder's output.
    """

    def __init__(self, d_model: int, n_head: int):
        super().__init__()
        self.ln_1, self.attn = LayerNorm(d_model), Attention(d_model, n_head)
        self.ln_2, self.cross = LayerNorm(d_model), Attention(d_model, n_head)
        self.ln_3, self.mlp = LayerNorm(d_model), MLP(d_model)

    def forward(self, x: torch.Tensor, memory: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln_1(x), causal=True)  # look at what has been written so far
        x = x + self.cross(self.ln_2(x), context=memory)  # look at the encoder's output
        x = x + self.mlp(self.ln_3(x))
        return x


# endregion


def count_parameters(module: nn.Module) -> int:
    return sum(p.numel() for p in module.parameters())


def parameter_breakdown(d_model: int, n_head: int) -> dict[str, int]:
    """How many parameters each part of a block has."""
    block = Block(d_model, n_head)
    return {
        "attention": count_parameters(block.attn),
        "mlp": count_parameters(block.mlp),
        "layer_norms": count_parameters(block.ln_1) + count_parameters(block.ln_2),
        "total": count_parameters(block),
    }


def main() -> None:
    seed_everything(0)
    d_model, n_head, n_tokens = 16, 4, 5
    block = Block(d_model, n_head)
    x = torch.randn(1, n_tokens, d_model)
    with torch.no_grad():
        writes = block_writes(block, x)

    print(f"input  {tuple(x.shape)}  ->  output {tuple(writes['out'].shape)}")
    print("how long each token's vector is, and how much each part added to it:")
    print(f"{'token':>5}  {'stream in':>9}  {'+ attention':>11}  {'+ mlp':>6}  {'stream out':>10}")
    for t in range(n_tokens):
        print(
            f"{t:>5}  {x[0, t].norm():9.2f}  {writes['attn'][0, t].norm():11.2f}"
            f"  {writes['mlp'][0, t].norm():6.2f}  {writes['out'][0, t].norm():10.2f}"
        )

    print("\nparameters of one GPT-2 small block (d_model = 768, 12 heads):")
    for name, count in parameter_breakdown(768, 12).items():
        print(f"  {name:<12}{count:>10,}")


if __name__ == "__main__":
    main()
