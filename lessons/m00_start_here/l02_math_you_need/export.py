"""Write the data the math page shows.

    uv run python -m lessons.m00_start_here.l02_math_you_need.export

Files written to web/public/data/m00_start_here/l02_math_you_need/:

* vectors.json: the two starting arrows and everything the page computes from them. The page
  computes live as you drag; these are the reference values its arithmetic is checked against.
* slope.json: ten steps down the valley, with the height and the slope at every place.
* distribution.json: logits turned into probabilities, and how sampled frequencies approach them.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m00_start_here.l02_math_you_need.probability import (
    LOGITS,
    OPTIONS,
    frequencies,
    sample,
    softmax,
)
from lessons.m00_start_here.l02_math_you_need.slopes import START, STEP_SIZE, slope, valley, walk
from lessons.m00_start_here.l02_math_you_need.vectors import (
    angle_degrees,
    cosine_similarity,
    dot,
)

LESSON = "m00_start_here/l02_math_you_need"
SEED = 0
KNIGHT = np.array([3.0, 1.0])
WIZARD = np.array([1.0, 3.0])
DRAW_COUNTS = (10, 100, 1_000, 10_000)


def build_vectors() -> dict:
    return {
        "a": KNIGHT,
        "b": WIZARD,
        "dot": dot(KNIGHT, WIZARD),
        "cosine": cosine_similarity(KNIGHT, WIZARD),
        "angle_degrees": angle_degrees(KNIGHT, WIZARD),
    }


def build_slope() -> dict:
    places = walk(valley, START, 10)
    return {
        "step_size": STEP_SIZE,
        "x": places,
        "height": [valley(x) for x in places],
        "slope": [slope(valley, x) for x in places],
    }


def build_distribution(rng: np.random.Generator) -> dict:
    probs = softmax(LOGITS)
    draws = sample(rng, probs, max(DRAW_COUNTS))
    return {
        "context": "The cat sat on the",
        "options": OPTIONS,
        "logits": LOGITS,
        "probs": probs,
        "draw_counts": DRAW_COUNTS,
        "frequencies": [frequencies(draws[:n], len(OPTIONS)) for n in DRAW_COUNTS],
    }


def main() -> None:
    rng = seed_everything(SEED)
    write_json(LESSON, "vectors", build_vectors(), seed=SEED, digits=6)
    write_json(LESSON, "slope", build_slope(), seed=SEED, digits=6)
    write_json(LESSON, "distribution", build_distribution(rng), seed=SEED, digits=6)
    print(f"Wrote vectors.json, slope.json and distribution.json for {LESSON}")


if __name__ == "__main__":
    main()
