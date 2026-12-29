"""Export the data that the "Observability and guardrails" page shows.

    uv run python -m lessons.m12_production_and_responsibility.l02_observability_and_guardrails.export

Reads recording.json (written once by record.py), so running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.app import PAGES
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.evaluate import (
    RECORDING,
    find,
    traces,
    try_threshold,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.questions import (
    QUESTIONS,
)

LESSON = "m12_production_and_responsibility/l02_observability_and_guardrails"
SHOWN = [0, 36, 25, 15, 39, 10]  # the tickets of the trace viewer


def build() -> dict:
    runs = traces()
    answers = []
    for question, trace in zip(QUESTIONS, runs, strict=True):
        answers.append(
            {
                "question": find(trace, "request").attributes["question"],  # already redacted
                "truth": question.truth,
                "right": question.right,
                "answer": find(trace, "model").attributes["output"],
                "support": find(trace, "output guard").attributes["support"],
            }
        )
    scores = [a["support"] for a in answers]
    right = [a["right"] for a in answers]
    return {
        "model": RECORDING["model"],
        "hardware": RECORDING["hardware"],
        "after_fix": RECORDING["after_fix"],
        "pages": PAGES,
        "answers": answers,
        "tickets": [
            {
                "index": i,
                "spans": [
                    {
                        "id": s.id,
                        "parent": s.parent,
                        "name": s.name,
                        "start": 1000 * s.start,
                        "end": 1000 * s.end,
                        "attributes": s.attributes,
                    }
                    for s in runs[i]
                ],
            }
            for i in SHOWN
        ],
        "checks": [
            {"threshold": t, **try_threshold(scores, right, t)} for t in (0.0, 0.3, 0.7, 0.9)
        ],
    }


def main() -> None:
    print(f"wrote {write_json(LESSON, 'traces', build())}")


if __name__ == "__main__":
    main()
