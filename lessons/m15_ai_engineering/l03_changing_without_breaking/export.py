"""Export the data that the "Changing without breaking" page shows.

    uv run python -m lessons.m15_ai_engineering.l03_changing_without_breaking.export

Reads the recorded answers and writes versions.json and release.json to
web/public/data/m15_ai_engineering/l03_changing_without_breaking/. No model runs here, and
running it twice gives identical files.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict

from lessons.common.export import write_json
from lessons.m15_ai_engineering.l03_changing_without_breaking import release as rollout
from lessons.m15_ai_engineering.l03_changing_without_breaking.cases import CASES, FRESH, KINDS
from lessons.m15_ai_engineering.l03_changing_without_breaking.checks import (
    FAILURES,
    count,
    failures,
)
from lessons.m15_ai_engineering.l03_changing_without_breaking.compare import (
    ALLOWED_DROP,
    MUST_PASS,
    compare,
    gate,
    load_answers,
    right_per_kind,
)
from lessons.m15_ai_engineering.l03_changing_without_breaking.prompts import VERSIONS
from lessons.m15_ai_engineering.l03_changing_without_breaking.record import REPEATS

LESSON = "m15_ai_engineering/l03_changing_without_breaking"
SHOWN = ("small-v2", "v1", "v2", "v3", "v4")
SHARES = (0.01, 0.05, 0.1, 0.25, 0.5, 1.0)


def build_versions() -> dict:
    """The cases, every answer with the name of its failure, and what the gate says."""
    runs = load_answers()
    named = {name: failures(CASES, runs[name]["answers"]) for name in SHOWN}
    fresh = {v: failures(FRESH, runs[f"fresh-{v}"]["answers"]) for v in VERSIONS}
    again = [failures(CASES, runs[f"v1-again-{i}"]["answers"]) for i in range(REPEATS)]
    pairs = [(old, new) for old in SHOWN for new in SHOWN if old != new]
    return {
        "kinds": KINDS,
        "failure_names": FAILURES,
        "allowed_drop": ALLOWED_DROP,
        "cases": [asdict(case) | {"must_pass": case.text in MUST_PASS} for case in CASES],
        "prompts": VERSIONS,
        "runs": {
            name: {
                "model": runs[name]["model"].split("/")[-1],
                "version": runs[name]["version"],
                "answers": runs[name]["answers"],
                "failures": named[name],
                "right": right_per_kind(CASES, named[name]),
            }
            for name in SHOWN
        },
        "pairs": {
            f"{old}>{new}": {
                "changes": Counter(compare(named[old], named[new])),
                "reasons": gate(CASES, named[old], named[new]),
            }
            for old, new in pairs
        },
        "fresh": {
            v: {"right": right_per_kind(FRESH, names), "failures": count(names)}
            for v, names in fresh.items()
        },
        "again": [names.count(None) for names in again],
    }


def build_release() -> dict:
    """The arithmetic of a gradual release at the shares and rates the page names."""
    return {
        "per_hour": rollout.PER_HOUR,
        "reaction_hours": rollout.REACTION_HOURS,
        "shares": SHARES,
        "table": {
            str(rate): {
                "messages": rollout.messages_to_notice(rate),
                "releases": [asdict(rollout.release(share, rate)) for share in SHARES],
            }
            for rate in (0.01, 0.03, 0.08)
        },
    }


def main() -> None:
    print(f"wrote {write_json(LESSON, 'versions', build_versions())}")
    print(f"wrote {write_json(LESSON, 'release', build_release())}")


if __name__ == "__main__":
    main()
