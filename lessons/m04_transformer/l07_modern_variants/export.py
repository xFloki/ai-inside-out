"""Export the data that the "Modern variants" page shows.

    uv run python -m lessons.m04_transformer.l07_modern_variants.export

Writes to web/public/data/m04_transformer/l07_modern_variants/. Running it twice gives identical
files: the clock times come from `measured.json`, which `measure.py` recorded once.
"""

from __future__ import annotations

import json

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l07_modern_variants.kv_cache import (
    DEEPSEEK_V3,
    DESIGNS,
    MiniGPT,
    cache_gigabytes,
    generate,
    numbers_per_token,
    rows_computed,
)
from lessons.m04_transformer.l07_modern_variants.measure import FILE

LESSON = "m04_transformer/l07_modern_variants"
SEED = 0
N_PROMPT, N_NEW = 4, 8


def build_race() -> dict:
    """Which token positions each version sends through the network, call by call."""
    model = MiniGPT(rng=seed_everything(SEED))
    prompt = [5, 17, 42, 8]
    tokens = generate(model, prompt, N_NEW, use_cache=True)
    return {
        "n_prompt": N_PROMPT,
        "n_new": N_NEW,
        "same_tokens": tokens == generate(model, prompt, N_NEW, use_cache=False),
        "calls": [
            {
                "length": N_PROMPT + i,
                "without_total": rows_computed(N_PROMPT, i + 1, False),
                "with_total": rows_computed(N_PROMPT, i + 1, True),
            }
            for i in range(N_NEW)
        ],
    }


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
    measured = json.loads(FILE.read_text(encoding="utf-8"))
    for name, data in (
        ("race", build_race()),
        ("budget", build_budget()),
        ("measured", measured),
    ):
        print(f"wrote {write_json(LESSON, name, data, seed=SEED)}")


if __name__ == "__main__":
    main()
