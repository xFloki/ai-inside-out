"""Export the data that the "Modern variants" page shows.

    uv run python -m lessons.m04_transformer.l07_modern_variants.export

Writes budget.json and experts.json to web/public/data/m04_transformer/l07_modern_variants/. Running it twice gives
identical files.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l07_modern_variants.grouped_query import (
    DEEPSEEK_V3,
    DESIGNS,
    cache_gigabytes,
    numbers_per_token,
)
from lessons.m04_transformer.l07_modern_variants.variants import MixtureOfExperts

LESSON = "m04_transformer/l07_modern_variants"
SEED = 0
N_EXPERT, TOP_K, N_TOKENS = 8, 2, 24


def build_experts() -> dict:
    """Which experts an untrained router picks for each of 24 random tokens."""
    rng = seed_everything(SEED)
    moe = MixtureOfExperts(d_model=16, n_expert=N_EXPERT, top_k=TOP_K, rng=rng)
    _, chosen = moe(rng.normal(size=(N_TOKENS, 16)))
    return {"n_expert": N_EXPERT, "top_k": TOP_K, "chosen": np.sort(chosen, axis=1)}


def build_budget() -> dict:
    shape = {k: v for k, v in DEEPSEEK_V3.items() if k != "n_layer"}
    per_token = {design: numbers_per_token(design, **shape) for design in DESIGNS}
    return {
        "shape": DEEPSEEK_V3,
        "bytes_each": 2,
        "designs": [
            {
                "name": design,
                "per_token": n,
                "gb_at_128k": cache_gigabytes(n, DEEPSEEK_V3["n_layer"], 128_000),
            }
            for design, n in per_token.items()
        ],
    }


def main() -> None:
    for name, data in (("budget", build_budget()), ("experts", build_experts())):
        print(f"wrote {write_json(LESSON, name, data, seed=SEED)}")


if __name__ == "__main__":
    main()
