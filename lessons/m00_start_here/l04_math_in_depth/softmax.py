"""Softmax, expected value and surprise.

Three formulas about a list of probabilities. Softmax makes the list, the expected value is the
average you would get from it, and surprise is what a model pays for giving an outcome a small
probability.

    uv run python -m lessons.m00_start_here.l04_math_in_depth.softmax
"""

from __future__ import annotations

import numpy as np

# The example of "The math you need" (the logits are made up): what follows "The cat sat on the"?
OPTIONS = ("mat", "sofa", "roof", "moon")
LOGITS = np.array([2.0, 1.0, 0.5, -1.0])


# region: softmax
def softmax(logits: np.ndarray) -> np.ndarray:
    """Turn any list of logits into probabilities: positive, and adding up to 1."""
    # Subtracting the largest logit first avoids overflow and gives the same result.
    exps = np.exp(logits - logits.max())
    return exps / exps.sum()


# endregion


# region: expectation
def expected_value(values: np.ndarray, probs: np.ndarray) -> float:
    """The long-run average: every value weighted by how often it happens."""
    return float(values @ probs)


def surprise(p: float) -> float:
    """-log(p): 0 for a sure thing, large for something the model thought unlikely."""
    return float(-np.log(p))


# endregion


def main() -> None:
    probs = softmax(LOGITS)
    print("e^z          ", dict(zip(OPTIONS, np.exp(LOGITS).round(2).tolist())))
    print("probabilities", dict(zip(OPTIONS, probs.round(2).tolist())))
    print("surprise     ", dict(zip(OPTIONS, [round(surprise(p), 2) for p in probs])))
    die = np.arange(1, 7)
    print("expected value of a fair die:", expected_value(die, np.full(6, 1 / 6)))


if __name__ == "__main__":
    main()
