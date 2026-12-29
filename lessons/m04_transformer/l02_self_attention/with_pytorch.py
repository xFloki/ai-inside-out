"""The same attention head, written with PyTorch's built-in function.

``self_attention`` in this lesson spells out four steps: score, mask, softmax,
blend. PyTorch ships those four steps as one call. The test suite checks that
both give the same numbers.

Run it:

    uv run python -m lessons.m04_transformer.l02_self_attention.with_pytorch
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F

from lessons.m04_transformer.l02_self_attention.self_attention import (
    causal_mask,
    self_attention,
    small_example,
)


# region: pytorch
def self_attention_torch(
    x: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
    causal: bool = False,
) -> np.ndarray:
    """One head. Score, mask, softmax and blend happen inside one PyTorch call."""
    x = torch.from_numpy(x)
    q, k, v = (x @ torch.from_numpy(w) for w in (w_q, w_k, w_v))  # each (T, d_head)
    return F.scaled_dot_product_attention(q, k, v, is_causal=causal).numpy()


# endregion


def main() -> None:
    np.set_printoptions(precision=3, suppress=True)
    example = small_example()
    x, head = example["x"], example["heads"][0]
    ours = self_attention(x, head["w_q"], head["w_k"], head["w_v"], causal_mask(len(x)))["output"]
    theirs = self_attention_torch(x, head["w_q"], head["w_k"], head["w_v"], causal=True)
    print("from scratch:\n", ours)
    print("PyTorch:\n", theirs)
    print("largest difference:", float(np.abs(ours - theirs).max()))


if __name__ == "__main__":
    main()
