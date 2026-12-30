"""Export the data that the "A loop that runs without you" page shows.

    uv run python -m lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.export

Writes to web/public/data/m15_ai_engineering/l04_a_loop_that_runs_without_you/. It plays the night
from the recorded replies, so it needs no model. Running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.loop import (
    BadRule,
    extract,
    is_right,
    run_night,
)
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.night import NIGHT, OLD_RULES
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.play import count
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.record import (
    CHECK_SETS,
    MODEL,
    load,
    replay,
)

LESSON = "m15_ai_engineering/l04_a_loop_that_runs_without_you"
BREAKER = 3


def found(alarm, rules: dict | None) -> dict:
    try:
        return extract(rules, alarm.page(alarm.games[0])) if rules else {}
    except BadRule:
        return {}


def build() -> dict:
    with_breaker = run_night(NIGHT, replay, ["fields"], breaker=BREAKER)
    runs, totals = {}, {}
    for checks in CHECK_SETS:
        name = "+".join(checks)
        results = run_night(NIGHT, replay, checks, breaker=None)
        runs[name] = [
            {
                "attempts": [
                    {
                        "rules": a.rules,
                        "problem": a.problem,
                        "name": found(alarm, a.rules).get("name"),
                        "price": found(alarm, a.rules).get("price"),
                    }
                    for a in results[alarm.shop].attempts
                ],
                "right": results[alarm.shop].status == "proposed"
                and is_right(alarm, results[alarm.shop].attempts[-1].rules),
            }
            for alarm in NIGHT
        ]
        totals[name] = {
            f"{attempts}{'b' if breaker else ''}": count(
                run_night(NIGHT, replay, checks, max_attempts=attempts, breaker=breaker)
            )
            for attempts in (1, 2, 3)
            for breaker in (None, BREAKER)
        }
    replies = load().values()
    return {
        "model": MODEL,
        "old_rules": OLD_RULES,
        "alarms": [
            {
                "time": alarm.time,
                "shop": alarm.shop,
                "change": alarm.change,
                "kind": alarm.kind,
                "page": alarm.page(alarm.games[0]),
                "name": alarm.games[0].name,
                "price": alarm.games[0].price,
                "yesterday": alarm.games[0].yesterday,
                "tripped": not with_breaker[alarm.shop].attempts,
            }
            for alarm in NIGHT
        ],
        "runs": runs,
        "totals": totals,  # the tests of the piece compare its own count with these
        "per_reply": {
            "seconds": sum(r["seconds"] for r in replies) / len(replies),
            "tokens_in": sum(r["tokens_in"] for r in replies) / len(replies),
            "tokens_out": sum(r["tokens_out"] for r in replies) / len(replies),
        },
    }


def main() -> None:
    print(f"wrote {write_json(LESSON, 'night', build())}")


if __name__ == "__main__":
    main()
