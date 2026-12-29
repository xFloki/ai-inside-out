"""Time one generated token at growing text lengths, with and without the KV cache.

    uv run python -m lessons.m04_transformer.l07_modern_variants.measure

Clock times change on every run, so they cannot be part of a reproducible export. This script
writes them once to `measured.json`, which is committed, and `export.py` copies them to the site.
"""

from __future__ import annotations

import json
import platform
import time
from pathlib import Path

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l07_modern_variants.kv_cache import MiniGPT

FILE = Path(__file__).with_name("measured.json")
LENGTHS = (8, 32, 64, 128, 192, 256, 320, 384, 448, 512)
REPEATS = 15


def milliseconds(call) -> float:
    """Median of a few runs, which ignores the odd slow one."""
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        call()
        times.append(time.perf_counter() - start)
    return float(np.median(times) * 1000)


def measure() -> list[dict]:
    rng = seed_everything(0)
    model = MiniGPT(rng=rng)
    rows = []
    for length in LENGTHS:
        tokens = rng.integers(0, 64, length).tolist()
        caches = [{} for _ in range(model.n_layer)]
        model(tokens[:-1], caches)

        def last_token(caches=caches, tokens=tokens):
            # Work on a copy of the lists, so that every repeat starts from the same cache.
            model(tokens[-1:], [dict(cache) for cache in caches])

        rows.append(
            {
                "length": length,
                "without_ms": round(milliseconds(lambda tokens=tokens: model(tokens)), 3),
                "with_ms": round(milliseconds(last_token), 3),
            }
        )
    return rows


def main() -> None:
    rows = measure()
    for row in rows:
        print(row, f"{row['without_ms'] / row['with_ms']:.0f}x")
    record = {"machine": f"{platform.machine()} CPU, NumPy {np.__version__}", "rows": rows}
    FILE.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
