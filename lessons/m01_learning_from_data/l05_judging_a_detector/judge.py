"""Judging a yes-or-no detector, from scratch: four counts, two shares, one price.

    uv run python -m lessons.m01_learning_from_data.l05_judging_a_detector.judge

``p`` is what the detector says, one number per case. ``bad`` is the truth: 1 for the rare kind
the detector looks for, 0 for the rest. It raises an alarm when ``p`` is above the threshold.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy import ndarray as Array


# region: counts
@dataclass
class Counts:
    caught: float  # bad, and an alarm
    missed: float  # bad, and no alarm
    false_alarms: float  # fine, and an alarm
    left_alone: float  # fine, and no alarm

    @property
    def recall(self) -> float:
        """Of the bad cases, the share that is caught."""
        return self.caught / (self.caught + self.missed)

    @property
    def precision(self) -> float:
        """Of the alarms, the share that is right."""
        alarms = self.caught + self.false_alarms
        return self.caught / alarms if alarms else float("nan")

    @property
    def accuracy(self) -> float:
        right = self.caught + self.left_alone
        wrong = self.missed + self.false_alarms
        return right / (right + wrong)


def count(p: Array, bad: Array, threshold: float) -> Counts:
    alarm, bad = p > threshold, bad == 1
    return Counts(
        int((alarm & bad).sum()),
        int((~alarm & bad).sum()),
        int((alarm & ~bad).sum()),
        int((~alarm & ~bad).sum()),
    )


# endregion


# region: rarity
def at_rarity(counts: Counts, share_bad: float, total: int = 1000) -> Counts:
    """The same detector on ``total`` cases of which ``share_bad`` are bad.

    Its two rates stay: which share of the bad cases it catches, and which share of the fine cases
    it disturbs. Only the sizes of the two groups change.
    """
    n_bad = total * share_bad
    disturbed = counts.false_alarms / (counts.false_alarms + counts.left_alone)
    return Counts(
        n_bad * counts.recall,
        n_bad * (1 - counts.recall),
        (total - n_bad) * disturbed,
        (total - n_bad) * (1 - disturbed),
    )


# endregion


# region: cost
def cost(
    counts: Counts,
    price_missed: float,
    price_false_alarm: float,
) -> float:
    missed = counts.missed * price_missed
    return missed + counts.false_alarms * price_false_alarm


def cheapest_threshold(
    p: Array,
    bad: Array,
    share_bad: float,
    price_missed: float,
    price_false_alarm: float,
) -> float:
    """Try every threshold that changes an answer."""

    def bill(threshold: float) -> float:
        counts = at_rarity(count(p, bad, threshold), share_bad)
        return cost(counts, price_missed, price_false_alarm)

    return min(np.unique([0.0, *p]), key=bill)


# endregion


# region: rule
def break_even(
    price_missed: float,
    price_false_alarm: float,
) -> float:
    """Where p · missed = (1 - p) · false alarm."""
    return price_false_alarm / (price_false_alarm + price_missed)


def for_new_rarity(
    p: Array,
    share_before: float,
    share_now: float,
) -> Array:
    """Honest probabilities, now that bad cases are rarer."""
    before = share_before / (1 - share_before)
    now = share_now / (1 - share_now)
    odds = p / (1 - p) * now / before
    return odds / (1 + odds)


# endregion


def average_miss(predicted: np.ndarray, true: np.ndarray) -> float:
    """For a predicted number instead of a yes or no: the mean absolute error."""
    return float(np.abs(np.asarray(predicted) - np.asarray(true)).mean())


def main() -> None:
    counts = Counts(caught=9, missed=1, false_alarms=20, left_alone=970)
    print("1,000 messages, 10 of them spam")
    print(f"accuracy  {counts.accuracy:.1%}   (doing nothing: 99.0%)")
    print(f"recall    {counts.recall:.1%}")
    print(f"precision {counts.precision:.1%}")
    print(f"cost      {cost(counts, 1, 10):.0f}   (doing nothing: 10)")


if __name__ == "__main__":
    main()
