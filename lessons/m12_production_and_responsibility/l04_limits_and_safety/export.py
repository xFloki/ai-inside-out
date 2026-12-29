"""Export the data that the "Limits and safety" page shows.

uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.export
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.m12_production_and_responsibility.l04_limits_and_safety.bias import (
    coin_correlation,
    coin_flips,
    correlation,
    find_direction,
    guess_pairs,
    lean,
    load,
    normalize,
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
    rows = [row[j] for j in jobs]
    percent = np.array(list(WOMEN_PERCENT.values()))
    leans = lean(vectors[rows], direction)
    before, after = pair_steps(vectors, row), pair_steps(clean, row)
    guesses = guess_pairs(after)
    second = correlation(lean(clean[rows], normalize(after.mean(axis=0))), percent)
    return {
        "correlation": round(correlation(leans, percent), 3),
        "second": {  # the jobs along what the 41 cleaned pairs share
            "correlation": round(second, 3),
            "coin": coin_correlation(after, clean[rows], percent, second),
        },
        "coin": round(coin_flips(after)[0], 3),  # pairs guessed right with sides at random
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
