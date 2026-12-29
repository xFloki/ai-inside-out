"""Why is the loss on held-back text higher? Two causes, measured apart.

    uv run python -m lessons.m05_llms.l01_pretraining.gap

About 2.5 minutes on 4 CPU cores. The last 10% of the corpus differs from the training text in
two ways: the model never read it, and it is a different part of the corpus (the rest of The Taming
of the Shrew, then The Tempest, a play it never met). This run also holds back every
tenth block of 5,000 characters from the first 90%. That text is unseen too, but it is
mixed in with the training text, so its loss separates memorization from a change of text.
"""

from __future__ import annotations

import torch

from lessons.common.data import tiny_shakespeare
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l01_pretraining.gpt import GPT, GPTConfig
from lessons.m05_llms.l01_pretraining.pretraining import (
    CharTokenizer,
    TrainConfig,
    estimate_loss,
    split_data,
    train,
)

BLOCK = 5_000


def hold_back_blocks(
    data: torch.Tensor, block: int = BLOCK, every: int = 10
) -> tuple[torch.Tensor, torch.Tensor]:
    """Split ``data`` into nine blocks of every ten to train on, and the tenth to test on."""
    held = (torch.arange(len(data)) // block) % every == every - 1
    return data[~held], data[held]


def main() -> None:
    seed_everything(0)
    text = tiny_shakespeare()
    tokenizer = CharTokenizer(text)
    first_plays, last_plays = split_data(tokenizer.encode(text))
    trained, same_plays = hold_back_blocks(first_plays)
    model = GPT(GPTConfig(vocab_size=tokenizer.vocab_size))
    print("step   trained on   unseen, mixed in     unseen, last 10%   ")

    def look(step: int, model: GPT) -> None:
        losses = [estimate_loss(model, d, n_batches=48) for d in (trained, same_plays, last_plays)]
        print(f"{step:5d}  {losses[0]:10.3f}   {losses[1]:18.3f}   {losses[2]:19.3f}")

    train(
        model,
        trained,
        last_plays,
        TrainConfig(),
        checkpoints=(500, 1000, 3000),
        on_checkpoint=look,
    )


if __name__ == "__main__":
    main()
