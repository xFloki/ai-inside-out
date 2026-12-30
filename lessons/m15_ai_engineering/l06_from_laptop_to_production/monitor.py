"""Watch the notes of a running service and say when to call somebody.

    uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.monitor

Reads the recorded day: 240 messages, with the model server swapped after the first 120.
"""

from __future__ import annotations

import json
from pathlib import Path

RECORDED = Path(__file__).parent / "recorded"
WINDOW, LIMIT = 20, 0.2


# region: alarm
def recent_share(bad: list[bool], window: int) -> list[float | None]:
    """After each message: the share of bad ones among the last ``window``."""
    return [
        sum(bad[end - window : end]) / window if end >= window else None
        for end in range(1, len(bad) + 1)
    ]


def first_alarm(bad: list[bool], window: int, limit: float) -> int | None:
    """The number of the message that sets the alarm off, counting from 1."""
    for number, share in enumerate(recent_share(bad, window), start=1):
        if share is not None and share > limit:
            return number
    return None


# endregion


def notes() -> list[dict]:
    lines = (RECORDED / "live.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def main() -> None:
    day = notes()
    alarm = first_alarm([note["problem"] is not None for note in day], WINDOW, LIMIT)
    print(f"alarm at message {alarm}: over {LIMIT:.0%} of the last {WINDOW} went to a person")
    for note in day[alarm - 3 : alarm]:
        print(f"  {note['model']}  {note['problem'] or 'ok':16} {note['answer']}")


if __name__ == "__main__":
    main()
