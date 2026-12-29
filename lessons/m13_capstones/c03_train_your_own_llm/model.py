"""Step 3: the model, a small GPT sized for a laptop.

The architecture is the one built line by line in m04_transformer/l05_build_a_gpt, without its
dropout and with a smaller start for the layers that write into the residual stream. Two more
things change. Attention uses PyTorch's fused function, which computes the same numbers faster, and the
output layer reuses the token embedding table (weight tying), which saves 197,000 parameters.

``B`` is batch, ``T`` time, ``C`` ``d_model`` and ``V`` the vocabulary size.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F


# region: config
@dataclass
class GPTConfig:
    vocab_size: int = 1024
    block_size: int = 192  # context: about 620 characters, most of a story
    n_layer: int = 4
    n_head: int = 6
    d_model: int = 192


# endregion


class Attention(nn.Module):
    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.n_head = config.n_head
        self.qkv = nn.Linear(config.d_model, 3 * config.d_model)
        self.proj = nn.Linear(config.d_model, config.d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        q, k, v = (
            part.view(B, T, self.n_head, C // self.n_head).transpose(1, 2)  # (B, heads, T, d_head)
            for part in self.qkv(x).split(C, dim=2)
        )
        out = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        return self.proj(out.transpose(1, 2).reshape(B, T, C))


# region: block
class Block(nn.Module):
    """Attention, then an MLP. Each reads a normalized copy and adds its result back."""

    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.ln1 = nn.LayerNorm(config.d_model)
        self.attn = Attention(config)
        self.ln2 = nn.LayerNorm(config.d_model)
        self.fc = nn.Linear(config.d_model, 4 * config.d_model)
        self.proj = nn.Linear(4 * config.d_model, config.d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln1(x))
        return x + self.proj(F.gelu(self.fc(self.ln2(x)), approximate="tanh"))


# endregion


# region: gpt
class GPT(nn.Module):
    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.config = config
        self.wte = nn.Embedding(config.vocab_size, config.d_model)
        self.wpe = nn.Embedding(config.block_size, config.d_model)
        self.blocks = nn.ModuleList(Block(config) for _ in range(config.n_layer))
        self.ln_f = nn.LayerNorm(config.d_model)
        for name, p in self.named_parameters():
            if p.dim() == 2:
                # Layers that write into the residual stream start smaller, as in GPT-2.
                scale = (2 * config.n_layer) ** -0.5 if name.endswith("proj.weight") else 1.0
                nn.init.normal_(p, std=0.02 * scale)
            elif "bias" in name:
                nn.init.zeros_(p)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        positions = torch.arange(ids.shape[1], device=ids.device)
        x = self.wte(ids) + self.wpe(positions)  # (B, T, C)
        for block in self.blocks:
            x = block(x)
        # Weight tying: a token's score is how well the final vector matches its embedding.
        return self.ln_f(x) @ self.wte.weight.T  # (B, T, V)


# endregion


def n_params(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def save_checkpoint(model: GPT, path, **extra) -> None:
    torch.save({"config": asdict(model.config), "state_dict": model.state_dict(), **extra}, path)


def load_checkpoint(path) -> GPT:
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    model = GPT(GPTConfig(**checkpoint["config"]))
    model.load_state_dict(checkpoint["state_dict"])
    return model.eval()
