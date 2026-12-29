"""The same objective in the `transformers` library, on a real pretrained model.

    uv run python -m lessons.m05_llms.l01_pretraining.with_transformers

Downloads `HuggingFaceTB/SmolLM2-135M` (Apache-2.0, about 270 MB) on the first run. It is a base
model: 135 million parameters pretrained with exactly the loss of this lesson, on subword tokens
instead of characters.
"""

from __future__ import annotations

import math

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from lessons.m05_llms.l01_pretraining.pretraining import next_token_loss

MODEL = "HuggingFaceTB/SmolLM2-135M"
TEXT = "I pray you, tell me what you think of this."


# region: transformers
def library_loss(model, input_ids: torch.Tensor) -> float:
    """Pass the tokens as their own labels. The library shifts them by one position for you."""
    return model(input_ids, labels=input_ids).loss.item()


def loss_by_hand(model, input_ids: torch.Tensor) -> float:
    """The same number with this lesson's function: predict token t + 1 from tokens 1..t."""
    logits = model(input_ids).logits  # (batch, time, vocab_size)
    return next_token_loss(logits[:, :-1], input_ids[:, 1:]).item()


# endregion


def main() -> None:
    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).eval()
    input_ids = tokenizer(TEXT, return_tensors="pt")["input_ids"]
    print(f"{input_ids.shape[1]} tokens:", [tokenizer.decode(i) for i in input_ids[0]])
    with torch.no_grad():
        print(f"loss from the library: {library_loss(model, input_ids):.4f} nats per token")
        print(f"loss by hand:          {loss_by_hand(model, input_ids):.4f} nats per token")
    size = len(tokenizer)
    print(f"a uniform guess over {size:,} tokens would cost {math.log(size):.2f}")


if __name__ == "__main__":
    main()
