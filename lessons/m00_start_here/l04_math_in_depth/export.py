"""Write the data the page about matrices and derivatives shows.

    uv run python -m lessons.m00_start_here.l04_math_in_depth.export

Files written to web/public/data/m00_start_here/l04_math_in_depth/:

* playground.json: the matrix presets with their determinants, and where each one sends the input
  vector. The page computes live as you drag; these are the values its arithmetic is checked against.
* derivative.json: the example curve, its exact slope, and the slope of shrinking secant lines.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m00_start_here.l04_math_in_depth.derivatives import (
    curve,
    curve_derivative,
    secant_slope,
)
from lessons.m00_start_here.l04_math_in_depth.matrices import PRESETS, apply, determinant

LESSON = "m00_start_here/l04_math_in_depth"
SEED = 0
PROBE = np.array([1.0, 2.0])  # the vector the matrix presets are applied to
SECANT_AT = 1.0
SECANT_STEPS = (1.0, 0.5, 0.1, 0.01, 0.001)


def build_playground() -> dict:
    return {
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
    x = np.linspace(-3.0, 3.0, 121)
    return {
        "formula": "x^2",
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


def main() -> None:
    seed_everything(SEED)
    write_json(LESSON, "playground", build_playground(), seed=SEED, digits=6)
    write_json(LESSON, "derivative", build_derivative(), seed=SEED, digits=6)
    print(f"Wrote playground.json and derivative.json for {LESSON}")


if __name__ == "__main__":
    main()
