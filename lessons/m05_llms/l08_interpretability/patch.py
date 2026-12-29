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
def patched_probs(model, ids: list[int], other_ids: list[int], block: int) -> torch.Tensor:
    """Next-token probabilities when ``block`` adds what it added in the other sentence. ``(vocab,)``."""
    other = residual_stream(model, other_ids)
    addition = other[block] - other[block - 1]  # what the block wrote, at every position
    x = residual_stream(model, ids)[block - 1] + addition  # (time, d_model)
    for later in model.transformer.h[block:]:
        out = later(x[None])
        x = (out[0] if isinstance(out, tuple) else out)[0]
    return F.softmax(model.lm_head(model.transformer.ln_f(x[-1])), dim=-1)


# endregion


def run(model, tokenizer) -> dict:
    """Probability of " Mary" in the original run and with each block patched."""
    ids, other_ids = encode(tokenizer, SENTENCE), encode(tokenizer, OTHER)
    assert len(ids) == len(other_ids)  # the names must line up
    mary = tokenizer.encode(" Mary")[0]
    original = float(logit_lens(model, residual_stream(model, ids))[-1, -1, mary])
    patched = [
        float(patched_probs(model, ids, other_ids, block)[mary])
        for block in range(1, len(model.transformer.h) + 1)
    ]
    return {"sentence": SENTENCE, "other": OTHER, "original": original, "patched": patched}


def main() -> None:
    result = run(*load_gpt2())
    print(f"{SENTENCE!r}\nP(' Mary') in the original run: {result['original']:.0%}")
    print("With one block's addition taken from the sentence about Anna:")
    for block, prob in enumerate(result["patched"], start=1):
        print(f"  block {block:2d}  {prob:5.0%}")


if __name__ == "__main__":
    main()
