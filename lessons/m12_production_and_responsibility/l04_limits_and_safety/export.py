"""Export the data that the "Limits and safety" page shows.

uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.export
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.m12_production_and_responsibility.l04_limits_and_safety.bias import (
    PAIRS,
    accuracy,
    correlation,
    find_direction,
    guess_side,
    lean,
    load,
    pick_extremes,
    remove,
)
from lessons.m12_production_and_responsibility.l04_limits_and_safety.occupations import (
    WOMEN_PERCENT,
)

LESSON = "m12_production_and_responsibility/l04_limits_and_safety"
BINS = 24


def neighbors(words: list[str], vectors: np.ndarray, i: int, k: int = 6) -> list[str]:
    order = np.argsort(-(vectors @ vectors[i]), kind="stable")
    return [words[j] for j in order[: k + 1] if j != i][:k]


def histogram(scores: np.ndarray, side: np.ndarray) -> dict:
    """How many words of each side fall in each bin of the classifier's score."""
    scores = scores / np.abs(scores).max()  # -1 to 1, so both versions share an axis
    edges = np.linspace(-1, 1, BINS + 1)
    return {
        "accuracy": round(accuracy(scores, side), 3),
        "she": np.histogram(scores[side == 1], edges)[0].tolist(),
        "he": np.histogram(scores[side == 0], edges)[0].tolist(),
    }


def build() -> dict:
    words, vectors, row = load()
    direction = find_direction(vectors, row)
    clean = remove(vectors, direction)
    jobs = list(WOMEN_PERCENT)
    leans = lean(vectors[[row[j] for j in jobs]], direction)
    skip = {w for pair in PAIRS for w in pair} | set(jobs)
    chosen, side = pick_extremes(words, lean(vectors, direction), skip)
    return {
        "pairs": PAIRS,
        "correlation": round(correlation(leans, np.array(list(WOMEN_PERCENT.values()))), 3),
        "jobs": [
            {
                "word": j,
                "lean": round(float(x), 3),
                "women": WOMEN_PERCENT[j],
                "neighbors": neighbors(words, vectors, row[j]),
            }
            for j, x in zip(jobs, leans, strict=True)
        ],
        "leftover": {
            "before": histogram(guess_side(vectors[chosen], side), side),
            "after": histogram(guess_side(clean[chosen], side), side),
        },
    }


def main() -> None:
    print(f"wrote {write_json(LESSON, 'bias', build())}")


if __name__ == "__main__":
    main()
