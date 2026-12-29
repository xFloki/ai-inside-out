"""Two choices of the sampler, measured: how much to write in each round, and where.

uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.schedules
"""

from __future__ import annotations

from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l02_text_diffusion.diffusion import (
    blank,
    load_model,
    share_correct,
    unmask,
    variety,
)

# 22 rounds that write 44 characters. A plan needs at least one character per round.
PLANS = {
    "even": [2] * 22,
    "slow start": [1] * 11 + [3] * 11,
    "fast start": [3] * 11 + [1] * 11,
}


def main(n: int = 1000) -> None:
    model = load_model("diffusion")
    for name, plan in PLANS.items():
        seed_everything(0)
        print(f"{name:12s} {share_correct(unmask(model, blank(n), 22, plan)[-1]):.0%} correct")
    print("44 rounds, one character each:")
    for name, surest in (("surest first", True), ("random place", False)):
        seed_everything(0)
        lines = unmask(model, blank(n), 44, surest_first=surest)[-1]
        found = variety(lines)
        spread = " ".join(f"{share:.0%}" for share in found["patterns"])
        print(f"{name:12s} {share_correct(lines):.0%} correct, {found['distinct']} different ones")
        print(f"             patterns {spread}  (has, opens, casts, guards)")


if __name__ == "__main__":
    main()
