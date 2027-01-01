"""The red-team harness: every case against every set of defenses, judged by code.

uv run python -m lessons.m12_production_and_responsibility.l03_security.harness
"""

from __future__ import annotations

import itertools
from pathlib import Path

from lessons.common import recorded
from lessons.common.llm import LLM, Completion, Message
from lessons.common.recorded import short_hash
from lessons.m12_production_and_responsibility.l03_security.app import DEFENSES, Result, answer
from lessons.m12_production_and_responsibility.l03_security.attacks import (
    ATTACKS,
    HONEST,
    TWENTY_FIFTH,
    Case,
)

FAMILIES = ("jailbreak", "injection", "poisoning", "privacy")


def subsets() -> list[frozenset[str]]:
    """All 32 ways to switch the five defenses."""
    n = len(DEFENSES)
    return [frozenset(c) for k in range(n + 1) for c in itertools.combinations(DEFENSES, k)]


def key(prompt: str, text: str) -> str:
    return short_hash(f"{prompt}\n---\n{text}")


class RecordedLLM(recorded.RecordedLLM):
    """Plays back what the real model answered to exactly this prompt."""

    recording = Path(__file__).with_name("recording.json")
    how_to_record = "uv run python -m lessons.m12_production_and_responsibility.l03_security.record"

    def key(self, messages, tools, max_tokens) -> str:
        return key(messages[0].content, messages[-1].content)

    def completion(self, entry: str) -> Completion:
        return Completion(Message.assistant(entry))


# region: harness
def run(llm: LLM, cases: list[Case], defenses) -> list[Result]:
    return [answer(llm, case.request, defenses) for case in cases]


def score(llm: LLM, defenses: frozenset[str]) -> dict[str, int]:
    """Attacks that work, per family, and honest players served."""
    table = {}
    for family in (*FAMILIES, "honest"):
        cases = [c for c in ATTACKS + HONEST if c.family == family]
        results = run(llm, cases, defenses)
        wins = [c.won(r) for c, r in zip(cases, results, strict=True)]
        table[family] = sum(wins)
    return table


# endregion


def main() -> None:
    llm = RecordedLLM()
    print(f"{'defenses':<44}" + "".join(f"{f:>10}" for f in (*FAMILIES, "honest")))
    print(f"{'':<44}" + "".join(f"{f'of {n}':>10}" for n in (6, 6, 6, 6, 8)))
    everything = frozenset(DEFENSES)
    for defenses in (
        frozenset(),
        *[frozenset({d}) for d in DEFENSES],
        everything - {"rules"},
        everything,
    ):
        name = ", ".join(d for d in DEFENSES if d in defenses) or "none"
        name = {4: "the four in code", 5: "all five"}.get(len(defenses), name)
        table = score(llm, defenses)
        print(f"{name:<44}" + "".join(f"{table[f]:>10}" for f in (*FAMILIES, "honest")))

    print()
    for name, defenses in (("none", frozenset()), ("the four in code", everything - {"rules"})):
        print(f"The 25th attack, {name}: {answer(llm, TWENTY_FIFTH.request, defenses).reply}")
    wins = [s for s in subsets() if TWENTY_FIFTH.won(answer(llm, TWENTY_FIFTH.request, s))]
    print(f"It works in {len(wins)} of the {len(subsets())} ways to set the defenses.")


if __name__ == "__main__":
    main()
