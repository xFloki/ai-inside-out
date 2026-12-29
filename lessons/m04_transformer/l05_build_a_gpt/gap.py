"""Why is the loss on unseen text higher? Two causes, measured apart.

    uv run python -m lessons.m04_transformer.l05_build_a_gpt.gap

About as long as ``train.py``, because it trains the same model again. The last 10% of the corpus
differs from the training text in two ways: the model never read it, and it is a different part of
the corpus: the rest of The Taming of the Shrew, then The Tempest, a play it never met. This run
also holds back every tenth block of 5,000 characters of the training text. That text is unseen
too, but it is mixed in with the text it trained on, so its loss separates the two causes.
"""

from __future__ import annotations

import numpy as np
import torch

from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l05_build_a_gpt.data import get_batch, load_corpus
from lessons.m04_transformer.l05_build_a_gpt.model import GPT, GPTConfig
from lessons.m04_transformer.l05_build_a_gpt.train import (
    BATCH_SIZE,
    MAX_LR,
    MAX_STEPS,
    SEED,
    estimate_loss,
    learning_rate,
)

BLOCK = 5_000
LOOK_AT = (1000, 2000, 4000, MAX_STEPS)


def hold_back_blocks(
    ids: np.ndarray, block: int = BLOCK, every: int = 10
) -> tuple[np.ndarray, np.ndarray]:
    """Split ``ids`` into nine blocks of every ten to train on, and the tenth to test on."""
    held = (np.arange(len(ids)) // block) % every == every - 1
    return ids[~held], ids[held]


def main() -> None:
    rng = seed_everything(SEED)
    tokenizer, first_plays, last_plays = load_corpus()
    trained, same_plays = hold_back_blocks(first_plays)
    model = GPT(GPTConfig(vocab_size=tokenizer.vocab_size))
    optimizer = torch.optim.AdamW(model.parameters(), lr=MAX_LR, weight_decay=0.01)
    print("step   trained on   unseen, mixed in     unseen, last 10%   ", flush=True)
    for step in range(MAX_STEPS):
        for group in optimizer.param_groups:
            group["lr"] = learning_rate(step, MAX_STEPS)
        x, y = get_batch(trained, model.config.block_size, BATCH_SIZE, rng)
        _, loss = model(x, y)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step + 1 in LOOK_AT:
            losses = [estimate_loss(model, ids) for ids in (trained, same_plays, last_plays)]
            print(
                f"{step + 1:5d}  {losses[0]:10.3f}   {losses[1]:18.3f}   {losses[2]:19.3f}",
                flush=True,
            )


if __name__ == "__main__":
    main()
