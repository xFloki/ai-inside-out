"""Play the recorded night again and count how it went.

uv run python -m lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.play
uv run python -m lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.play fields others
"""

from __future__ import annotations

import sys

from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.loop import (
    CHECKS,
    Result,
    is_right,
    run_night,
)
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.night import NIGHT
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.record import replay


def count(results: dict[str, Result]) -> dict[str, int]:
    """What a person finds in the morning, compared with the truth."""
    seen = {"right": 0, "wrong": 0, "person": 0, "calls": 0}
    for alarm in NIGHT:
        result = results[alarm.shop]
        seen["calls"] += len(result.attempts)
        if result.status != "proposed":
            seen["person"] += 1
        else:
            seen["right" if is_right(alarm, result.attempts[-1].rules) else "wrong"] += 1
    return seen


def main(checks: list[str]) -> None:
    results = run_night(NIGHT, replay, checks)
    for alarm in NIGHT:
        result = results[alarm.shop]
        note = result.status
        if note == "proposed":
            note += "" if is_right(alarm, result.attempts[-1].rules) else ", but wrong"
        elif result.attempts:
            note += f": {result.attempts[-1].problem}"
        print(f"{alarm.time}  {alarm.shop:17} {len(result.attempts)} calls  {note}")
    print(count(results))


if __name__ == "__main__":
    main(sys.argv[1:] or [name for name in CHECKS if name != "yesterday-strict"])
