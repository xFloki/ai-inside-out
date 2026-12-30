"""Export the data that the "From laptop to production" page shows.

    uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.export

Reads the two recordings and writes ``gates`` and ``live``. Nothing is run again, so running it
twice gives identical files. ``changes.py`` and ``live.py`` make the recordings.
"""

from __future__ import annotations

import difflib
import json
import tempfile
from pathlib import Path

from lessons.common.export import write_json
from lessons.m15_ai_engineering.l06_from_laptop_to_production.changes import CHANGES, NEEDED
from lessons.m15_ai_engineering.l06_from_laptop_to_production.gate import is_right
from lessons.m15_ai_engineering.l06_from_laptop_to_production.monitor import (
    LIMIT,
    RECORDED,
    WINDOW,
    first_alarm,
    notes,
    recent_share,
)
from lessons.m15_ai_engineering.l06_from_laptop_to_production.traffic import day, fixed_cases

LESSON = "m15_ai_engineering/l06_from_laptop_to_production"
WINDOWS, LIMITS = (5, 10, 20, 40), (0.05, 0.1, 0.2, 0.3)


def last_words(output: str) -> str:
    """The lines a person would read: the failed assertion, or else the last line."""
    lines = [line.strip() for line in output.strip().splitlines()]
    failed = [line for line in lines if line.startswith("E   ") and "assert" in line]
    return "\n".join([*failed, lines[-1]])


def edited(change: str) -> list[str]:
    """The lines that a change takes out (-) and puts in (+), without their indentation."""
    names = ("app.py", "prompt.txt")
    before = {name: (RECORDED.parent / name).read_text(encoding="utf-8") for name in names}
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)
        for name, text in before.items():
            (copy / name).write_text(text, encoding="utf-8")
        CHANGES[change](copy)
        after = {file.name: file.read_text(encoding="utf-8") for file in copy.iterdir()}
    shown = []
    for name in names:
        for line in difflib.ndiff(before[name].splitlines(), after[name].splitlines()):
            if line[0] in "+-" and line[2:].strip():
                shown.append(f"{line[0]} {line[2:].strip()}")
    return shown + [f"+ a new file: {name}" for name in sorted(after.keys() - before.keys())]


def gates() -> dict:
    recorded = json.loads((RECORDED / "gates.json").read_text(encoding="utf-8"))
    return {
        "needed": NEEDED,
        "cases": len(fixed_cases()),
        "edits": {change: edited(change) for change in CHANGES},
        "changes": {
            change: {
                gate: {
                    "passed": result["passed"],
                    "seconds": result["seconds"],
                    "says": last_words(result["output"]),
                }
                for gate, result in results.items()
            }
            for change, results in recorded.items()
        },
    }


def live() -> dict:
    seen = notes()
    truth = day(len(seen))
    bad = [note["problem"] is not None for note in seen]
    keep = ("message", "model", "answer", "problem", "queue", "order", "ms")
    return {
        "window": WINDOW,
        "limit": LIMIT,
        "notes": [
            {**{key: note[key] for key in keep}, "right": is_right(case, note)}
            for note, case in zip(seen, truth, strict=True)
        ],
        # for the test of the TypeScript port
        "alarms": [
            {"window": w, "limit": limit, "at": first_alarm(bad, w, limit)}
            for w in WINDOWS
            for limit in LIMITS
        ],
        "shares": recent_share(bad, WINDOW),
    }


def main() -> None:
    for name, data in (("gates", gates()), ("live", live())):
        print(f"wrote {write_json(LESSON, name, data)}")


if __name__ == "__main__":
    main()
