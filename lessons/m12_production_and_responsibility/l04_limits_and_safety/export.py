"""Export the data that the "Limits and safety" page shows.

uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.export
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.m12_production_and_responsibility.l04_limits_and_safety.bias import (
    correlation,
    find_direction,
    guess_pairs,
    lean,
    load,
    pair_steps,
    remove,
)
from lessons.m12_production_and_responsibility.l04_limits_and_safety.occupations import (
    JOBS,
    WOMEN_PERCENT,
)
from lessons.m12_production_and_responsibility.l04_limits_and_safety.pairs import NEW_PAIRS

LESSON = "m12_production_and_responsibility/l04_limits_and_safety"


def neighbors(words: list[str], vectors: np.ndarray, i: int, k: int = 6) -> list[str]:
    order = np.argsort(-(vectors @ vectors[i]), kind="stable")
    return [words[j] for j in order[: k + 1] if j != i][:k]


def build() -> dict:
    words, vectors, row = load()
    direction = find_direction(vectors, row)
    clean = remove(vectors, direction)
    jobs = list(WOMEN_PERCENT)
    leans = lean(vectors[[row[j] for j in jobs]], direction)
    before, after = pair_steps(vectors, row), pair_steps(clean, row)
    guesses = guess_pairs(after)
    return {
        "correlation": round(correlation(leans, np.array(list(WOMEN_PERCENT.values()))), 3),
        "jobs": [
            {
                "word": j,
                "lean": round(float(x), 3),
                "women": WOMEN_PERCENT[j],
                "row": JOBS[j][1],
                "neighbors": neighbors(words, vectors, row[j]),
            }
            for j, x in zip(jobs, leans, strict=True)
        ],
        "pairs": [
            {
                "words": pair,
                "before": round(float(gap), 3),  # she-word minus he-word, along the direction
                "after": round(float(guess), 3),  # the same along what the other pairs share
            }
            for pair, gap, guess in zip(NEW_PAIRS, before @ direction, guesses, strict=True)
        ],
    }


def main() -> None:
    print(f"wrote {write_json(LESSON, 'bias', build())}")


if __name__ == "__main__":
    main()
