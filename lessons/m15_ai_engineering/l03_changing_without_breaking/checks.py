"""Score one answer, and give each failure a name.

"73 of 100" tells you that something is wrong. The name tells you what to fix, and
counting names shows when a change brings a mistake you never had before.
"""

from __future__ import annotations

import json
from collections import Counter

from lessons.m15_ai_engineering.l03_changing_without_breaking.cases import QUEUES, Case

FAILURES = {
    "unreadable": "the program cannot read the answer",
    "invented number": "it gave an order number and the customer gave none",
    "missed number": "it left out the order number",
    "wrong number": "it gave a different number from the one the customer gave",
    "wrong queue": "the order number is right and the queue is not",
}


# region: failure
def read(answer: str) -> dict | None:
    """The two fields, or None if it is no use."""
    try:
        fields = json.loads(answer)
    except json.JSONDecodeError:
        return None
    if not isinstance(fields, dict):
        return None
    if fields.get("queue") not in QUEUES:
        return None
    order = fields.get("order", "")  # "" is not a number, so a missing order fails too
    is_number = isinstance(order, str) and order.isdigit()
    return fields if order is None or is_number else None


def failure(case: Case, answer: str) -> str | None:
    """What went wrong, or None if all is right."""
    fields = read(answer)
    if fields is None:
        return "unreadable"
    if fields["order"] != case.order:
        if case.order is None:
            return "invented number"
        if fields["order"] is None:
            return "missed number"
        return "wrong number"
    if fields["queue"] != case.queue:
        return "wrong queue"
    return None


# endregion


def failures(cases: tuple[Case, ...], answers: list[str]) -> list[str | None]:
    return [failure(case, answer) for case, answer in zip(cases, answers, strict=True)]


def count(names: list[str | None]) -> dict[str, int]:
    """How many of each failure, in the order of ``FAILURES``."""
    seen = Counter(names)
    return {name: seen[name] for name in FAILURES}
