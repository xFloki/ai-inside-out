"""The twelve heads of one GPT-2 layer on one sentence: real evidence that heads specialise.

The model (about 550 MB) is downloaded from Hugging Face the first time.
"""

from __future__ import annotations

import numpy as np

MODEL_ID = "openai-community/gpt2"
TEXT = "The animal didn't cross the street because it was too tired"
LAYER = 4


def layer_attention(text: str = TEXT, layer: int = LAYER) -> dict:
    """Run GPT-2 small on ``text``; return its tokens and the weights of every head of ``layer``."""
    import torch
    from transformers import GPT2LMHeadModel, GPT2TokenizerFast

    tokenizer = GPT2TokenizerFast.from_pretrained(MODEL_ID)
    model = GPT2LMHeadModel.from_pretrained(MODEL_ID, attn_implementation="eager").eval()
    ids = [tokenizer.bos_token_id, *tokenizer.encode(text)]  # start token first, as in training
    with torch.no_grad():
        out = model(torch.tensor([ids]), output_attentions=True)
    weights = out.attentions[layer][0].numpy()  # (n_head, T, T)
    return {
        "model": MODEL_ID,
        "layer": layer,
        "tokens": [tokenizer.decode([i]) for i in ids],
        "weights": np.round(weights, 3),
    }
