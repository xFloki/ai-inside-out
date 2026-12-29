"""The training loss of this lesson with a masked language model from Hugging Face Transformers.

uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.with_transformers
"""

from __future__ import annotations

import numpy as np
import torch
from transformers import BertConfig, BertForMaskedLM

from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l02_text_diffusion.sentences import (
    LENGTH,
    MASK,
    VOCAB,
    all_sentences,
    encode,
)


# region: transformers
def tiny_bert() -> BertForMaskedLM:
    config = BertConfig(
        vocab_size=VOCAB,
        hidden_size=64,
        num_hidden_layers=3,
        num_attention_heads=4,
        intermediate_size=256,
        max_position_embeddings=LENGTH,
    )
    return BertForMaskedLM(config)


def diffusion_step_loss(model: BertForMaskedLM, text: torch.Tensor) -> torch.Tensor:
    share = torch.rand(len(text), 1)  # BERT always hides 15%; diffusion hides 0% to 100%
    hidden = torch.rand(text.shape) < share
    labels = text.masked_fill(~hidden, -100)  # -100: not graded
    return model(input_ids=text.masked_fill(hidden, MASK), labels=labels).loss


# endregion


def main() -> None:
    seed_everything(0)
    model = tiny_bert()
    text = torch.tensor(np.array([encode(s) for s in all_sentences()]))
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    for step in range(41):
        loss = diffusion_step_loss(model, text)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if step % 20 == 0:
            print(f"step {step:3d}  loss {loss.item():.2f}")


if __name__ == "__main__":
    main()
