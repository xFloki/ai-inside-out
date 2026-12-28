"""Write the data the maths page shows.

    uv run python -m lessons.m00_start_here.l02_math_you_need.export

Files written to web/public/data/m00_start_here/l02_math_you_need/:

* playground.json: the starting vectors of the playground with their readouts, and the matrix
  presets with their determinants. The page computes live as you drag; these are the reference
  values its arithmetic is checked against.
* derivative.json: the example curve, its exact slope, and the slope of shrinking secant lines.
* distribution.json: scores turned into probabilities, and how sampled frequencies approach them.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m00_start_here.l02_math_you_need.derivatives import (
    curve,
    curve_derivative,
    secant_slope,
)
from lessons.m00_start_here.l02_math_you_need.matrices import PRESETS, apply, determinant
from lessons.m00_start_here.l02_math_you_need.probability import (
    OPTIONS,
    SCORES,
    expected_value,
    frequencies,
    sample,
    softmax,
    surprise,
)
from lessons.m00_start_here.l02_math_you_need.vectors import (
    angle_degrees,
    cosine_similarity,
    dot,
    norm,
    project,
)

LESSON = "m00_start_here/l02_math_you_need"
SEED = 0
START_A = np.array([3.0, 1.0])
START_B = np.array([2.0, 2.0])
PROBE = np.array([1.0, 2.0])  # the vector the matrix presets are applied to
SECANT_AT = 2.0
SECANT_STEPS = (1.0, 0.5, 0.1, 0.01, 0.001)
DRAW_COUNTS = (10, 100, 1_000, 10_000)


def build_playground() -> dict:
    return {
        "vectors": {
            "a": START_A,
            "b": START_B,
            "dot": dot(START_A, START_B),
            "norm_a": norm(START_A),
            "norm_b": norm(START_B),
            "cosine": cosine_similarity(START_A, START_B),
            "angle_degrees": angle_degrees(START_A, START_B),
            "projection_of_a_onto_b": project(START_A, START_B),
        },
        "probe": PROBE,
        "presets": [
            {
                "id": name,
                "matrix": M,
                "determinant": determinant(M),
                "description": description,
                "probe_image": apply(M, PROBE),
            }
            for name, (M, description) in PRESETS.items()
        ],
    }


def build_derivative() -> dict:
    x = np.linspace(-2.5, 2.5, 101)
    return {
        "formula": "x^3 - 3x",
        "x": x,
        "f": curve(x),
        "slope": curve_derivative(x),
        "secant": {
            "at": SECANT_AT,
            "exact": curve_derivative(SECANT_AT),
            "h": SECANT_STEPS,
            "slope": [secant_slope(curve, SECANT_AT, h) for h in SECANT_STEPS],
        },
    }


def build_distribution(rng: np.random.Generator) -> dict:
    probs = softmax(SCORES)
    draws = sample(rng, probs, max(DRAW_COUNTS))
    return {
        "context": "The cat sat on the",
        "options": OPTIONS,
        "scores": SCORES,
        "probs": probs,
        "surprise": [surprise(p) for p in probs],
        "draw_counts": DRAW_COUNTS,
        "frequencies": [frequencies(draws[:n], len(OPTIONS)) for n in DRAW_COUNTS],
        "first_draws": draws[:20],
        "fair_die_expected_value": expected_value(np.arange(1, 7), np.full(6, 1 / 6)),
    }


def main() -> None:
    rng = seed_everything(SEED)
    write_json(LESSON, "playground", build_playground(), seed=SEED, digits=6)
    write_json(LESSON, "derivative", build_derivative(), seed=SEED, digits=6)
    write_json(LESSON, "distribution", build_distribution(rng), seed=SEED, digits=6)
    print(f"Wrote playground.json, derivative.json and distribution.json for {LESSON}")


if __name__ == "__main__":
    main()
