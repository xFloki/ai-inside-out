"""Release to a few users first: how long until you notice, and what it costs.

A test set only holds what you thought of. Real traffic holds the rest, so the first
release goes to a small share of it while you watch a signal, for example the number of
answers the program could not read.

    uv run python -m lessons.m15_ai_engineering.l03_changing_without_breaking.release
"""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil, log

PER_HOUR = 200  # messages the help desk gets: made up for this lesson
REACTION_HOURS = 1.0  # from the first alarm until the old version is back: made up too


# region: release
def messages_to_notice(rate: float, sure: float = 0.95) -> int:
    """Messages the new version must handle to be this ``sure`` of having failed once."""
    return ceil(log(1 - sure) / log(1 - rate))


@dataclass(frozen=True)
class Release:
    hours_to_first: float  # until the first failure, on average
    hours_to_be_sure: float  # until you are 95% sure to have seen one
    bad_answers: float  # on average, if you switch back at the first one


def release(share: float, rate: float) -> Release:
    """Send ``share`` of the traffic to a version that fails at ``rate``."""
    per_hour = share * PER_HOUR
    return Release(
        hours_to_first=1 / rate / per_hour,
        hours_to_be_sure=messages_to_notice(rate) / per_hour,
        bad_answers=1 + rate * per_hour * REACTION_HOURS,
    )


# endregion


def main() -> None:
    for rate in (0.08, 0.01):
        print(
            f"fails on {rate:.0%} of messages: {messages_to_notice(rate)} messages to be 95% sure"
        )
        for share in (1.0, 0.25, 0.05, 0.01):
            r = release(share, rate)
            print(
                f"  {share:>4.0%} of traffic: first failure after {r.hours_to_first:5.1f} h"
                f" on average, 95% sure after {r.hours_to_be_sure:5.1f} h,"
                f" {r.bad_answers:4.1f} bad answers"
            )


if __name__ == "__main__":
    main()
