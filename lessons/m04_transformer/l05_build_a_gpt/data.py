"""Text in, integers out: the corpus, the character tokenizer and the training batches.

The model never sees letters. It sees integers between 0 and ``vocab_size - 1``,
one per character, and learns to predict the integer that comes next.
"""

from __future__ import annotations

import numpy as np
import torch

from lessons.common.data import tiny_shakespeare


# region: tokenizer
class CharTokenizer:
    """One token per distinct character, numbered in sorted order."""

    def __init__(self, text: str) -> None:
        self.chars = sorted(set(text))
        self.char_to_id = {ch: i for i, ch in enumerate(self.chars)}

    @property
    def vocab_size(self) -> int:
        return len(self.chars)

    def encode(self, text: str) -> list[int]:
        return [self.char_to_id[ch] for ch in text]

    def decode(self, ids) -> str:
        return "".join(self.chars[int(i)] for i in ids)


# endregion


def load_corpus() -> tuple[CharTokenizer, np.ndarray, np.ndarray]:
    """Tiny Shakespeare as token ids: the first 90% to train on, the last 10% to validate."""
    text = tiny_shakespeare()
    tokenizer = CharTokenizer(text)
    ids = np.array(tokenizer.encode(text), dtype=np.int64)
    n_train = int(0.9 * len(ids))
    return tokenizer, ids[:n_train], ids[n_train:]


# region: get_batch
def get_batch(
    ids: np.ndarray, block_size: int, batch_size: int, rng: np.random.Generator
) -> tuple[torch.Tensor, torch.Tensor]:
    """Cut ``batch_size`` random windows out of the corpus.

    ``x`` is a window of ``block_size`` tokens and ``y`` is the same window moved one
    step to the right, so ``y[:, t]`` is the token that follows ``x[:, : t + 1]``.
    One window therefore holds ``block_size`` prediction problems, not one.
    """
    starts = rng.integers(0, len(ids) - block_size - 1, size=batch_size)
    x = np.stack([ids[s : s + block_size] for s in starts])  # (batch, time)
    y = np.stack([ids[s + 1 : s + block_size + 1] for s in starts])  # (batch, time)
    return torch.from_numpy(x), torch.from_numpy(y)


# endregion
