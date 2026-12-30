"""One model call that survives a bad minute: which failures to retry, how long to wait, when to stop.

Nothing here talks to a network. ``send`` is any function that returns a :class:`Reply`.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass

BASE = 1.0  # seconds, the longest first wait
LONGEST = 30.0  # seconds, the longest wait of all


@dataclass(frozen=True)
class Reply:
    status: int
    text: str = ""
    retry_after: float | None = None  # seconds, from the header of the same name
    code: str = ""  # the provider's own name for the error


class CallFailed(Exception):
    def __init__(self, reply: Reply, tries: int) -> None:
        super().__init__(f"status {reply.status} after {tries} tries")
        self.reply, self.tries = reply, tries


# region: worth
def worth_retrying(reply: Reply) -> bool:
    """Can the same request, sent again, work?"""
    if reply.code == "enforced_spend_limit_reached":
        return False  # a 429 too, but it lasts until next month
    return reply.status in (408, 409, 429) or reply.status >= 500


# endregion


# region: wait
def wait_before(attempt: int, retry_after: float | None, rng) -> float:
    """Seconds to wait after failed try number `attempt` (0, 1, 2...)."""
    longest = min(LONGEST, BASE * 2**attempt)
    return (retry_after or 0) + rng.uniform(0, longest)


# endregion


# region: call
def call(send, tries=6, deadline=60.0, clock=time, rng=random) -> Reply:
    """Send until it works, or until it is no longer worth it."""
    start = clock.monotonic()
    for attempt in range(tries):
        try:
            reply = send()
        except TimeoutError:
            reply = Reply(408)  # no reply in time
        if reply.status == 200:
            return reply
        wait = wait_before(attempt, reply.retry_after, rng)
        too_late = clock.monotonic() + wait - start > deadline
        last = attempt == tries - 1
        if last or too_late or not worth_retrying(reply):
            break
        clock.sleep(wait)
    raise CallFailed(reply, attempt + 1)


# endregion


def layers_of_retries(tries: int, layers: int) -> int:
    """How often the bottom call is sent when every layer above it retries too."""

    def attempt(layer: int, count: Callable[[], None]) -> bool:
        if layer == 0:
            count()
            return False  # the service is down
        return any(attempt(layer - 1, count) for _ in range(tries))

    sent = [0]

    def count() -> None:
        sent[0] += 1

    attempt(layers, count)
    return sent[0]
