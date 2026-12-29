"""A real Mamba layer from Hugging Face Transformers, tiny and with random weights.

uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.with_transformers
"""

from __future__ import annotations

import torch
from transformers import MambaConfig, MambaForCausalLM

from lessons.common.seeds import seed_everything


# region: transformers
def tiny_mamba() -> MambaForCausalLM:
    seed_everything(0)
    config = MambaConfig(vocab_size=64, hidden_size=32, state_size=16, num_hidden_layers=2)
    return MambaForCausalLM(config).eval()


@torch.no_grad()
def state_shape(model: MambaForCausalLM, n_tokens: int) -> tuple[int, ...]:
    """Read a text of n_tokens and return the shape of what the first layer remembers."""
    tokens = torch.randint(64, (1, n_tokens))
    memory = model(tokens, use_cache=True).cache_params
    return tuple(memory.layers[0].recurrent_states[0].shape)


# endregion


def main() -> None:
    model = tiny_mamba()
    for n_tokens in (10, 1000):
        print(
            f"{n_tokens:5d} tokens read, state (batch, channels, state):",
            state_shape(model, n_tokens),
        )


if __name__ == "__main__":
    main()
