"""Compare two versions case by case, and decide whether the new one may go out.

Two totals tell you which version is better on average. The pairs tell you what the
change did: which cases it fixed, and which ones worked before and do not work now.

Run the demo from the repository root. It exits with code 1 when the gate says no, which
is what stops a merge in continuous integration:

    uv run python -m lessons.m15_ai_engineering.l03_changing_without_breaking.compare v1 v2
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from math import comb

from lessons.m15_ai_engineering.l03_changing_without_breaking.cases import CASES, KINDS, Case
from lessons.m15_ai_engineering.l03_changing_without_breaking.checks import count, failures
from lessons.m15_ai_engineering.l03_changing_without_breaking.prompts import CANDIDATE, IN_USE
from lessons.m15_ai_engineering.l03_changing_without_breaking.record import RECORDED, is_current

OUTCOMES = ("still right", "fixed", "broken", "still wrong")

# Cases that may never fail, whatever the average says. Chosen before looking at any answer.
MUST_PASS = (
    "Please delete my account and all my personal data.",
    "Someone signed in to my profile from another country.",
    "I was charged twice for order 48213.",
)
ALLOWED_DROP = 2  # cases that one kind may lose

# One entry per case: the name of its failure, or None when the answer was right.
Results = list[str | None]


# region: pairs
def outcome(before: str | None, after: str | None) -> str:
    """What the change did to one case."""
    if before is None:
        return "still right" if after is None else "broken"
    return "fixed" if after is None else "still wrong"


def compare(before: Results, after: Results) -> list[str]:
    return [outcome(b, a) for b, a in zip(before, after, strict=True)]


# endregion


# region: luck
def chance_of_luck(fixed: int, broken: int) -> float:
    """If each changed case were a coin toss, how often would they split at least this unevenly?"""
    changed = fixed + broken
    if changed == 0:
        return 1.0
    tail = sum(comb(changed, k) for k in range(min(fixed, broken) + 1)) / 2**changed
    return min(1.0, 2 * tail)


# endregion


def right_per_kind(cases: tuple[Case, ...], results: Results) -> Counter:
    return Counter(case.kind for case, name in zip(cases, results, strict=True) if name is None)


# region: gate
def gate(cases, before: Results, after: Results) -> list[str]:
    """The reasons not to release. None? Go ahead."""
    was = right_per_kind(cases, before)
    now = right_per_kind(cases, after)
    a, b = was.total(), now.total()
    reasons = []
    if b < a:
        reasons.append(f"total fell from {a} to {b}")
    for kind in KINDS:
        a, b = was[kind], now[kind]
        if a - b > ALLOWED_DROP:
            reasons.append(f"'{kind}' fell from {a} to {b}")
    for case, name in zip(cases, after, strict=True):
        if case.text in MUST_PASS and name:
            reasons.append(f"must pass: {case.text!r} ({name})")
    return reasons


# endregion


def load_answers() -> dict[str, dict]:
    """Every recorded run by name (see ``record.py``)."""
    return json.loads(RECORDED.read_text(encoding="utf-8"))


def main(old: str = IN_USE, new: str = CANDIDATE) -> int:
    runs = load_answers()
    for name in (old, new):
        if not is_current(name, runs):
            print(f"STOP\n  {name} has no answers for its present text: run record.py")
            return 1
    before = failures(CASES, runs[old]["answers"])
    after = failures(CASES, runs[new]["answers"])

    print(f"{'right':<18}{old:>9}{new:>9}")
    print(f"{'all':<18}{before.count(None):>9}{after.count(None):>9}")
    was, now = right_per_kind(CASES, before), right_per_kind(CASES, after)
    for kind in KINDS:
        print(f"  {kind:<16}{was[kind]:>9}{now[kind]:>9}")

    print("failures")
    then, today = count(before), count(after)
    for name in then:
        print(f"  {name:<16}{then[name]:>9}{today[name]:>9}")

    changes = Counter(compare(before, after))
    luck = chance_of_luck(changes["fixed"], changes["broken"])
    print(f"\nfixed {changes['fixed']}, broken {changes['broken']}")
    print(f"a coin would split them at least this unevenly {luck:.0%} of the time")

    reasons = gate(CASES, before, after)
    print("\nRELEASE" if not reasons else "\nSTOP")
    for reason in reasons:
        print(f"  {reason}")
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
