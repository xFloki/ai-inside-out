"""The same cache in Hugging Face Transformers, on a tiny model with random weights.

uv run python -m lessons.m04_transformer.l07_modern_variants.with_transformers
"""

from __future__ import annotations

import torch
from transformers import LlamaConfig, LlamaForCausalLM

from lessons.common.seeds import seed_everything


# region: transformers
def tiny_llama() -> LlamaForCausalLM:
    seed_everything(0)
    config = LlamaConfig(
        vocab_size=64,
        hidden_size=128,
        intermediate_size=256,
        num_hidden_layers=2,
        num_attention_heads=8,  # query heads
        num_key_value_heads=2,  # fewer than 8 makes it grouped-query attention
    )
    return LlamaForCausalLM(config).eval()


@torch.no_grad()
def compare(model: LlamaForCausalLM, prompt: torch.Tensor) -> tuple[bool, tuple[int, ...]]:
    """Generate with and without the cache, and look at what the cache holds."""
    options = {"max_new_tokens": 20, "do_sample": False}
    cached = model.generate(prompt, use_cache=True, **options)  # the default
    plain = model.generate(prompt, use_cache=False, **options)
    cache = model(prompt, use_cache=True).cache  # `past_key_values` in older versions
    return torch.equal(cached, plain), tuple(cache.layers[0].keys.shape)


# endregion


def main() -> None:
    same, shape = compare(tiny_llama(), torch.tensor([[5, 17, 42, 8]]))
    print("same tokens with and without the cache:", same)
    print("keys of layer 0 (batch, key heads, tokens, d_head):", shape)


if __name__ == "__main__":
    main()
