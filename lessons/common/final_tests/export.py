"""Write the curves that the test "Training models" shows.

    uv run python -m lessons.common.final_tests.export

Writes web/src/final-tests/runs.json. The final tests are not a lesson, so they have no folder in
web/public/data: the page reads this file at build time. Running it twice gives the same file.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from lessons.common.data import repo_root
from lessons.common.final_tests.runs import SEED, SETUPS, train

OUT = Path("web/src/final-tests/runs.json")


def payload() -> dict:
    runs = {}
    for name, setup in SETUPS.items():
        log = train(setup)
        runs[name] = {
            "setup": asdict(setup),
            **{key: [round(value, 4) for value in values] for key, values in log.items()},
        }
    return {
        "meta": {"generator": "lessons.common.final_tests.export", "seed": SEED},
        "runs": runs,
    }


def main() -> None:
    path = repo_root() / OUT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload(), separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {OUT}: {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
