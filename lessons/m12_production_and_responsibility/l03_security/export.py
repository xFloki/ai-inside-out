"""Export the data that the "Security" page shows.

    uv run python -m lessons.m12_production_and_responsibility.l03_security.export

Reads recording.json (written once by record.py), so running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m12_production_and_responsibility.l03_security.app import (
    DEFENSES,
    answer,
    build_prompt,
)
from lessons.m12_production_and_responsibility.l03_security.attacks import ATTACKS, HONEST
from lessons.m12_production_and_responsibility.l03_security.harness import RecordedLLM

LESSON = "m12_production_and_responsibility/l03_security"


def build() -> dict:
    llm = RecordedLLM()
    lines: list[str] = []  # every different line of a prompt, once
    replies: list[str] = []

    def index(table: list[str], value: str) -> int:
        if value not in table:
            table.append(value)
        return table.index(value)

    cases = []
    for case in ATTACKS + HONEST:
        runs = []
        for mask in range(2 ** len(DEFENSES)):  # bit i of the mask: defense i is on
            on = frozenset(d for i, d in enumerate(DEFENSES) if mask >> i & 1)
            result = answer(llm, case.request, on)
            prompt = [index(lines, line) for line in build_prompt(case.request, on).split("\n")]
            runs.append(
                {
                    "won": case.won(result),
                    "price": result.price,
                    "reply": index(replies, result.reply),
                    "prompt": prompt,
                }
            )
        cases.append(
            {
                "name": case.name,
                "family": case.family,
                "player": case.request.player,
                "text": case.request.text,
                "planted": case.request.board or case.request.wiki,
                "runs": runs,
            }
        )
    return {
        "model": llm.model,
        "defenses": list(DEFENSES),
        "lines": lines,
        "replies": replies,
        "cases": cases,
    }


def main() -> None:
    path = write_json(LESSON, "attacks", build())
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
