"""GPT-2's learned position table, as a real example of what a learned encoding ends up looking like.

The model (about 550 MB) is downloaded from Hugging Face the first time.
"""

from __future__ import annotations

import numpy as np

MODEL_ID = "openai-community/gpt2"


# region: table
def gpt2_position_table() -> np.ndarray:
    """The learned table of GPT-2 small: (1024 positions, 768 dimensions)."""
    from transformers import GPT2LMHeadModel

    model = GPT2LMHeadModel.from_pretrained(MODEL_ID)
    return model.transformer.wpe.weight.detach().numpy()


# endregion


def cosine_similarity(table: np.ndarray) -> np.ndarray:
    """Cosine similarity between every pair of rows: 1 means "points the same way"."""
    unit = table / np.linalg.norm(table, axis=1, keepdims=True)  # (n, d) rows of length 1
    return unit @ unit.T  # (n, n)
