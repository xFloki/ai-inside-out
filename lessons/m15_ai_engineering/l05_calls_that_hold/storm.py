"""Forty requests at the same second, against a service that allows two per second.

A simulation with a clock that is only a number, so it runs in milliseconds and always the same.
"""

from __future__ import annotations

import heapq
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from statistics import mean

from lessons.m15_ai_engineering.l05_calls_that_hold.calls import wait_before

REQUESTS, TRIES = 40, 6
RATE, SIZE = 2.0, 4  # the service: 2 requests per second, 4 at once after a quiet moment
REFUSAL = 0.1  # seconds until a refusal comes back
SEED = 6  # the run on the page: 37 answered, the average of 200 runs is 37.3


# region: bucket
class Bucket:
    """The rate limit of a service: every request takes a coin."""

    def __init__(self, rate: float, size: int):
        self.rate, self.size = rate, size
        self.coins, self.last = float(size), 0.0

    def take(self, now: float) -> bool:
        earned = (now - self.last) * self.rate
        self.coins = min(self.size, self.coins + earned)
        self.last = now
        if self.coins < 1 - 1e-9:
            return False  # refused: 429
        self.coins -= 1
        return True


# endregion


# region: pacer
class Pacer:
    """Our own limit, so that we never reach theirs."""

    def __init__(self, rate: float):
        self.gap, self.free = 1 / rate, 0.0

    def slot(self, now: float) -> float:
        start = max(now, self.free)
        self.free = start + self.gap
        return start


# endregion


@dataclass(frozen=True)
class Strategy:
    id: str
    label: str
    wait: Callable[[int, random.Random], float]
    paced: bool = False


STRATEGIES = [
    Strategy("at_once", "at once", lambda attempt, rng: 0.0),
    Strategy("one_second", "after 1 s", lambda attempt, rng: 1.0),
    Strategy("doubling", "doubling", lambda attempt, rng: 2.0**attempt),
    Strategy("jitter", "doubling, random", lambda attempt, rng: wait_before(attempt, None, rng)),
    Strategy("paced", "no hurry", lambda attempt, rng: wait_before(attempt, None, rng), paced=True),
]


@dataclass
class Storm:
    events: list[tuple[float, int, bool]] = field(default_factory=list)  # (second, request, ok)
    answered: int = 0
    gave_up: int = 0

    @property
    def sent(self) -> int:
        return len(self.events)

    @property
    def end(self) -> float:
        """When the last request that got through was sent."""
        return max(second for second, _, ok in self.events if ok)


def simulate(strategy: Strategy, seed: int = SEED) -> Storm:
    rng, bucket, pacer, storm = random.Random(seed), Bucket(RATE, SIZE), Pacer(RATE), Storm()
    queue = [(pacer.slot(0.0) if strategy.paced else 0.0, i, 0) for i in range(REQUESTS)]
    heapq.heapify(queue)
    while queue:
        now, request, attempt = heapq.heappop(queue)
        ok = bucket.take(now)
        storm.events.append((now, request, ok))
        if ok:
            storm.answered += 1
        elif attempt + 1 == TRIES:
            storm.gave_up += 1
        else:
            again = now + REFUSAL + strategy.wait(attempt, rng)
            heapq.heappush(queue, (again, request, attempt + 1))
    return storm


def average(strategy: Strategy, runs: int = 200) -> dict[str, float]:
    storms = [simulate(strategy, seed) for seed in range(runs)]
    return {
        "answered": mean(s.answered for s in storms),
        "sent": mean(s.sent for s in storms),
        "end": mean(s.end for s in storms),
    }
