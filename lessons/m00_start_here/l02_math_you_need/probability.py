"""Probability distributions.

A model that predicts does not answer with one thing. It answers with a distribution: a
probability for every option, all adding up to 1. This file turns logits into a distribution and
samples from it.

    uv run python -m lessons.m00_start_here.l02_math_you_need.probability
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything

# An illustrative example (the logits are made up): what comes after "The cat sat on the"?
OPTIONS = ("mat", "sofa", "roof", "moon")
LOGITS = np.array([2.0, 1.0, 0.5, -1.0])


# region: softmax
def softmax(logits: np.ndarray) -> np.ndarray:
    """Turn any list of logits into probabilities: positive, and adding up to 1."""
    # Subtracting the largest logit first avoids overflow and gives the same result.
    exps = np.exp(logits - logits.max())
    return exps / exps.sum()


# endregion


# region: sample
def sample(rng: np.random.Generator, probs: np.ndarray, n: int) -> np.ndarray:
    """Draw n options at random, each with its own probability. Returns their indices."""
    return rng.choice(len(probs), size=n, p=probs)


def frequencies(draws: np.ndarray, n_options: int) -> np.ndarray:
    """Share of the draws that landed on each option."""
    return np.bincount(draws, minlength=n_options) / len(draws)


# endregion


def main() -> None:
    rng = seed_everything(0)
    probs = softmax(LOGITS)
    print("logits       ", dict(zip(OPTIONS, LOGITS.tolist())))
    print("probabilities", dict(zip(OPTIONS, probs.round(3).tolist())), f"sum = {probs.sum():.3f}")

    draws = sample(rng, probs, 10_000)
    for n in (10, 100, 1_000, 10_000):
        print(f"after {n:>6} draws:", frequencies(draws[:n], len(OPTIONS)).round(3).tolist())


if __name__ == "__main__":
    main()
