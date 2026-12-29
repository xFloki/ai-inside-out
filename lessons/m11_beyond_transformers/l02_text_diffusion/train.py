"""Train the two models of the lesson and store their weights with the site's data.

    uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.train

Run it only if you change the model or the language: the trained weights are committed. Add
`diffusion` or `left_to_right` to train only one of them (about 6 minutes each on 2 CPU cores).
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable

import torch

from lessons.common.export import write_tensors
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l02_text_diffusion.diffusion import (
    LESSON,
    blank,
    diffusion_loss,
    left_to_right_loss,
    share_correct,
    unmask,
    write_left_to_right,
)
from lessons.m11_beyond_transformers.l02_text_diffusion.model import TinyTransformer
from lessons.m11_beyond_transformers.l02_text_diffusion.sentences import encode, patterns

STEPS, BATCH, LEARNING_RATE = 4000, 128, 3e-3


def train(causal: bool, loss_fn: Callable, steps: int = STEPS) -> TinyTransformer:
    """Adam with a one-cycle learning rate, the same recipe for both models."""
    seed_everything(0)
    model = TinyTransformer(causal)
    groups = [torch.tensor([encode(s).tolist() for s in group]) for group in patterns()]
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, LEARNING_RATE, total_steps=steps)
    for step in range(steps):
        text = torch.cat([g[torch.randint(len(g), (BATCH // len(groups),))] for g in groups])
        loss = loss_fn(model, text)
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        schedule.step()
        if step % 500 == 0:
            print(f"  step {step:5d}  loss {loss.item():.3f}")
    return model.eval()


def main() -> None:
    for name, causal, loss_fn in (
        ("diffusion", False, diffusion_loss),
        ("left_to_right", True, left_to_right_loss),
    ):
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        start = time.time()
        model = train(causal, loss_fn)
        n_params = sum(p.numel() for p in model.parameters())
        print(f"{name}: {n_params} parameters, {time.time() - start:.0f} s")
        write_tensors(LESSON, name, model.state_dict(), seed=0)
        if causal:
            print("  correct:", share_correct(write_left_to_right(model, 1000)))
        else:
            for steps in (1, 2, 4, 8, 16, 44):
                lines = unmask(model, blank(1000), steps)[-1]
                print(f"  correct in {steps:2d} steps:", share_correct(lines))


if __name__ == "__main__":
    main()
