"""Answer or pass it on: what a confidence score buys, from scratch.

    uv run python -m lessons.m07_rag.l09_knowing_when_not_to_answer.answer_or_pass

Every question ends in one of three ways: a right answer, a wrong answer, or no answer. *Coverage*
is the share of all questions that get an answer. The *error rate* is the share of those answers
that is wrong. A threshold on a confidence score trades one for the other.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np


# region: outcome
@dataclass(frozen=True)
class Outcome:
    right: int
    wrong: int
    passed: int  # no answer: the question goes to a person

    @property
    def coverage(self) -> float:
        """Of all questions, the share that gets an answer."""
        answered = self.right + self.wrong
        return answered / (answered + self.passed)

    @property
    def error_rate(self) -> float:
        """Of the answers given, the share that is wrong."""
        answered = self.right + self.wrong
        return self.wrong / answered if answered else 0.0

    def bill(self, price_wrong: float, price_passed: float) -> float:
        return self.wrong * price_wrong + self.passed * price_passed


def answer_above(
    threshold: float,
    score: np.ndarray,
    is_right: np.ndarray,
) -> Outcome:
    """Show the answers that score above the threshold.

    An answer that already declines has a score of minus infinity.
    """
    shown = score > threshold
    right = int((shown & is_right).sum())
    wrong = int((shown & ~is_right).sum())
    return Outcome(right, wrong, len(score) - right - wrong)


# endregion


# region: curve
def curve(score: np.ndarray, is_right: np.ndarray) -> list[Outcome]:
    """One outcome per useful threshold, from strict to loose."""
    stops = np.unique(score[np.isfinite(score)])[::-1]
    looser = np.append(stops[1:], -np.inf)
    return [answer_above(t, score, is_right) for t in looser]


# endregion


# region: choose
def loosest_allowed(
    score: np.ndarray,
    is_right: np.ndarray,
    max_error: float,
) -> float:
    """The lowest threshold that keeps the error rate in bounds."""
    allowed = np.inf  # nothing gets through
    for threshold in np.unique([-np.inf, *score]):
        outcome = answer_above(threshold, score, is_right)
        if outcome.error_rate <= max_error:
            allowed = threshold
            break
    return float(allowed)


# endregion


def ranking_quality(score: np.ndarray, is_right: np.ndarray) -> float:
    """Chance that a right answer scores above a wrong one. 0.5 is a coin, 1 is perfect."""
    answered = np.isfinite(score)
    right, wrong = score[answered & is_right], score[answered & ~is_right]
    above = (right[:, None] > wrong).mean() + 0.5 * (right[:, None] == wrong).mean()
    return float(above)


def tally(verdicts: Sequence[str]) -> Outcome:
    return Outcome(*(list(verdicts).count(v) for v in ("right", "wrong", "declined")))


def main() -> None:
    score = np.array([0.99, 0.97, 0.95, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.2])
    is_right = np.array([1, 1, 1, 0, 1, 1, 0, 1, 0, 0]) == 1
    print("threshold  answered  wrong  coverage  error rate  bill (wrong 10, passed 1)")
    for threshold in (0.0, 0.45, 0.65, 0.92):
        o = answer_above(threshold, score, is_right)
        print(
            f"{threshold:9.2f}  {o.right + o.wrong:8d}  {o.wrong:5d}  {o.coverage:8.0%}"
            f"  {o.error_rate:10.0%}  {o.bill(10, 1):4.0f}"
        )


if __name__ == "__main__":
    main()
