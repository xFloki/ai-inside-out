"""A GPT in about 100 lines of PyTorch.

The architecture is GPT-2's, shrunk: token and position embeddings, a stack of
identical blocks (causal self-attention, then an MLP, each added back to the
residual stream), a final normalisation and a linear layer that turns the last
vector into one score per character.

Shape comments use ``B`` for batch, ``T`` for time (position in the context),
``C`` for ``d_model`` and ``V`` for ``vocab_size``.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F


# region: config
@dataclass
class GPTConfig:
    vocab_size: int = 65  # distinct characters in Tiny Shakespeare
    block_size: int = 128  # context length: how many characters the model can look back
    n_layer: int = 4
    n_head: int = 4
    d_model: int = 128  # width of the residual stream
    dropout: float = 0.1


# endregion


# region: attention
class CausalSelfAttention(nn.Module):
    """Every position gathers information from itself and the positions before it."""

    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        assert config.d_model % config.n_head == 0
        self.n_head = config.n_head
        self.query = nn.Linear(config.d_model, config.d_model)
        self.key = nn.Linear(config.d_model, config.d_model)
        self.value = nn.Linear(config.d_model, config.d_model)
        self.proj = nn.Linear(config.d_model, config.d_model)
        self.dropout = nn.Dropout(config.dropout)
        # Lower-triangular matrix of ones: position t may look at positions 0..t only.
        mask = torch.tril(torch.ones(config.block_size, config.block_size))
        self.register_buffer("mask", mask, persistent=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        d_head = C // self.n_head
        # Split each vector into n_head smaller ones: (B, T, C) -> (B, n_head, T, d_head)
        q = self.query(x).view(B, T, self.n_head, d_head).transpose(1, 2)
        k = self.key(x).view(B, T, self.n_head, d_head).transpose(1, 2)
        v = self.value(x).view(B, T, self.n_head, d_head).transpose(1, 2)

        scores = q @ k.transpose(-2, -1) / math.sqrt(d_head)  # (B, n_head, T, T)
        scores = scores.masked_fill(self.mask[:T, :T] == 0, float("-inf"))
        weights = F.softmax(scores, dim=-1)  # each row sums to 1
        weights = self.dropout(weights)

        out = weights @ v  # (B, n_head, T, d_head)
        out = out.transpose(1, 2).reshape(B, T, C)  # glue the heads back together
        return self.dropout(self.proj(out))


# endregion


# region: block
class MLP(nn.Module):
    """Widen to 4 x d_model, apply GELU, narrow back. Works on each position alone.

    GELU is a smooth ReLU. The ``tanh`` form is the formula GPT-2 used, and it needs
    nothing beyond ``tanh``, so the NumPy and browser versions can match it exactly.
    """

    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.fc = nn.Linear(config.d_model, 4 * config.d_model)
        self.proj = nn.Linear(4 * config.d_model, config.d_model)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.dropout(self.proj(F.gelu(self.fc(x), approximate="tanh")))


class Block(nn.Module):
    """Attention moves information between positions; the MLP processes it in place.

    Both read a normalised copy of the residual stream and add their result back.
    """

    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.ln1 = nn.LayerNorm(config.d_model)
        self.attn = CausalSelfAttention(config)
        self.ln2 = nn.LayerNorm(config.d_model)
        self.mlp = MLP(config)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln1(x))
        x = x + self.mlp(self.ln2(x))
        return x


# endregion


# region: gpt
class GPT(nn.Module):
    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.config = config
        self.wte = nn.Embedding(config.vocab_size, config.d_model)  # what the token is
        self.wpe = nn.Embedding(config.block_size, config.d_model)  # where it is
        self.dropout = nn.Dropout(config.dropout)
        self.blocks = nn.ModuleList(Block(config) for _ in range(config.n_layer))
        self.ln_f = nn.LayerNorm(config.d_model)
        self.lm_head = nn.Linear(config.d_model, config.vocab_size, bias=False)
        self.apply(self._init_weights)

    def forward(
        self, idx: torch.Tensor, targets: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        B, T = idx.shape
        assert self.config.block_size >= T, "the context is longer than block_size"
        positions = torch.arange(T, device=idx.device)
        x = self.wte(idx) + self.wpe(positions)  # (B, T, C)
        x = self.dropout(x)
        for block in self.blocks:
            x = block(x)
        logits = self.lm_head(self.ln_f(x))  # (B, T, V): a prediction at every position

        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.view(B * T, -1), targets.view(B * T))
        return logits, loss

    # endregion

    def _init_weights(self, module: nn.Module) -> None:
        """Small random weights, zero biases: at step 0 every character is about equally likely."""
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
        if isinstance(module, nn.Linear) and module.bias is not None:
            nn.init.zeros_(module.bias)

    def n_params(self) -> int:
        return sum(p.numel() for p in self.parameters())

    # region: generate
    @torch.no_grad()
    def generate(
        self,
        idx: torch.Tensor,
        max_new_tokens: int,
        *,
        temperature: float = 1.0,
        generator: torch.Generator | None = None,
    ) -> torch.Tensor:
        """Append ``max_new_tokens`` tokens to ``idx`` (B, T), one at a time."""
        self.eval()
        for _ in range(max_new_tokens):
            context = idx[:, -self.config.block_size :]  # the model sees at most block_size tokens
            logits, _ = self(context)
            logits = (
                logits[:, -1, :] / temperature
            )  # only the last position predicts the next token
            probs = F.softmax(logits, dim=-1)
            next_id = torch.multinomial(probs, num_samples=1, generator=generator)
            idx = torch.cat([idx, next_id], dim=1)
        return idx

    # endregion


def save_checkpoint(model: GPT, path, **extra) -> None:
    """Write the weights, the configuration and anything in ``extra`` to one file."""
    torch.save({"config": asdict(model.config), "state_dict": model.state_dict(), **extra}, path)


def load_checkpoint(path) -> tuple[GPT, dict]:
    """Rebuild a model from a file written by :func:`save_checkpoint`."""
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    model = GPT(GPTConfig(**checkpoint["config"]))
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return model, checkpoint
