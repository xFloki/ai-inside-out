"""Two checks on the explanation: is it size, and is it only fading?

    uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.controls

1. A selective model that is smaller than the plain one. If size were the reason, it would forget.
2. The trained plain model again, with everything that noise writes into the state set to zero.
   What improves was lost to clutter; what is still missing was lost to fading.
"""

from __future__ import annotations

import torch

from lessons.m11_beyond_transformers.l01_state_space_and_hybrids.experiment import (
    KEYS,
    KeyTracker,
    evaluate,
    train,
)


@torch.no_grad()
def silence_noise(model: KeyTracker) -> KeyTracker:
    """Noise events still make the state of a plain model fade, but add nothing to it."""
    model.embed.weight[len(KEYS) :] = 0
    return model


def after_40(model: KeyTracker) -> float:
    return evaluate(model)["accuracy_by_age"][40]


def main() -> None:
    def show(name: str, model: KeyTracker) -> None:
        n_params = sum(p.numel() for p in model.parameters())
        print(f"{name:28s} {n_params:4d} parameters  {after_40(model):4.0%} right after 40 events")

    plain = train(selective=False)
    show("plain", plain)
    show("plain, noise writes nothing", silence_noise(plain))
    show("plain, larger", train(selective=False, d_model=40))
    show("selective, smaller", train(selective=True, d_model=8))


if __name__ == "__main__":
    main()
