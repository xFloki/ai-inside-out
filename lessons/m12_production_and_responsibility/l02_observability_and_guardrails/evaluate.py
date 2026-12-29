"""What the recorded traces say: how often the assistant is right, and what a guard would change.

uv run python -m lessons.m12_production_and_responsibility.l02_observability_and_guardrails.evaluate
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.questions import (
    QUESTIONS,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.tracer import (
    Span,
    print_waterfall,
)

RECORDING = json.loads(Path(__file__).with_name("recording.json").read_text())


def traces() -> list[list[Span]]:
    return [[Span(**span) for span in trace] for trace in RECORDING["traces"]]


def find(trace: list[Span], name: str) -> Span:
    return next(span for span in trace if span.name == name)


# region: guard
def try_threshold(scores: list[float], right: list[bool], threshold: float):
    """Count what an output guard at this threshold would hold back."""
    blocked = [score < threshold for score in scores]
    pairs = list(zip(blocked, right, strict=True))
    return {
        "wrong_blocked": sum(b and not r for b, r in pairs),
        "wrong_sent": sum(not b and not r for b, r in pairs),
        "right_blocked": sum(b and r for b, r in pairs),
        "right_sent": sum(not b and r for b, r in pairs),
    }


# endregion


# region: sample
def error_rate(wrong: int, n: int) -> tuple[float, float]:
    """The share of wrong answers in a sample, and its 95% margin."""
    rate = wrong / n
    return rate, 1.96 * math.sqrt(rate * (1 - rate) / n)


# endregion


def main() -> None:
    runs = traces()
    right = [q.right for q in QUESTIONS]
    scores = [find(t, "output guard").attributes["support"] for t in runs]

    print(QUESTIONS[0].text)
    print_waterfall(runs[0])
    print("search:", find(runs[0], "search").attributes["pages"])
    print("answer:", find(runs[0], "request").attributes["answer"])
    print("truth: ", QUESTIONS[0].truth)

    rate, margin = error_rate(right.count(False), len(right))
    print(f"\n{right.count(False)} of {len(right)} wrong: {rate:.0%}, give or take {margin:.0%}")
    print("threshold   wrong blocked   wrong sent   right blocked   right sent")
    for threshold in (0.0, 0.3, 0.5, 0.7, 0.9):
        r = try_threshold(scores, right, threshold)
        print(
            f"{threshold:9.1f} {r['wrong_blocked']:15d} {r['wrong_sent']:12d}"
            f" {r['right_blocked']:15d} {r['right_sent']:12d}"
        )


if __name__ == "__main__":
    main()
