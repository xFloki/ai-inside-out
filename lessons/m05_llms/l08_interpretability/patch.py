"""Activation patching: does the model use what a block writes?

Run "When Mary and John …" and "When Anna and John …". Then run the first sentence
again, but let one block add to the stream what it added in the second. If the answer
"Mary" collapses, that block's addition matters for it.

    uv run python -m lessons.m05_llms.l08_interpretability.patch
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

from lessons.m05_llms.l08_interpretability.logit_lens import (
    encode,
    load_gpt2,
    logit_lens,
    residual_stream,
)

SENTENCE = "When Mary and John went to the store, John gave a drink to"
OTHER = "When Anna and John went to the store, John gave a drink to"


# region: patch
@torch.no_grad()
def patched_probs(
    model, ids: list[int], other_ids: list[int], block: int, position: int | None = None
) -> torch.Tensor:
    """Next-token probabilities when ``block`` adds what it added in the other sentence. ``(vocab,)``.

    With ``position``, only that token gets the other addition.
    """
    other = residual_stream(model, other_ids)
    addition = other[block] - other[block - 1]  # what the block wrote, at every position
    own = residual_stream(model, ids)
    if position is not None:
        only = own[block] - own[block - 1]
        only[position] = addition[position]
        addition = only
    x = own[block - 1] + addition  # (time, d_model)
    for later in model.transformer.h[block:]:
        out = later(x[None])
        x = (out[0] if isinstance(out, tuple) else out)[0]
    return F.softmax(model.lm_head(model.transformer.ln_f(x[-1])), dim=-1)


# endregion


def run(model, tokenizer) -> dict:
    """Probability of each name in the original run and with each block patched."""
    ids, other_ids = encode(tokenizer, SENTENCE), encode(tokenizer, OTHER)
    assert len(ids) == len(other_ids)  # the names must line up
    mary, anna = tokenizer.encode(" Mary")[0], tokenizer.encode(" Anna")[0]
    original = logit_lens(model, residual_stream(model, ids))[-1, -1]  # (vocab,)
    patched = [
        patched_probs(model, ids, other_ids, block)
        for block in range(1, len(model.transformer.h) + 1)
    ]
    name = next(i for i, (a, b) in enumerate(zip(ids, other_ids)) if a != b)
    return {
        "sentence": SENTENCE,
        "other": OTHER,
        "original": float(original[mary]),
        "original_other": float(original[anna]),
        "patched": [float(p[mary]) for p in patched],
        "patched_other": [float(p[anna]) for p in patched],
        # Block 1 again, with the swap only at the token where the sentences differ.
        "block_1_at_name": float(patched_probs(model, ids, other_ids, 1, name)[mary]),
    }


def main() -> None:
    result = run(*load_gpt2())
    print(
        f"{SENTENCE!r}\nOriginal run: ' Mary' {result['original']:.0%}, ' Anna' {result['original_other']:.0%}"
    )
    print("With one block's addition taken from the sentence about Anna:")
    rows = zip(result["patched"], result["patched_other"])
    for block, (mary, anna) in enumerate(rows, start=1):
        print(f"  block {block:2d}  Mary {mary:4.0%}  Anna {anna:4.0%}")
    print(f"Block 1, only at the name itself: Mary {result['block_1_at_name']:.0%}")


if __name__ == "__main__":
    main()
