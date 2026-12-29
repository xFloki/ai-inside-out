"""Evaluate the eight harnesses: six tasks, forty trials each, and an honest error bar.

uv run python -m lessons.m08_agents.l09_harness_and_loops.evals
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import product
from math import comb

from lessons.m08_agents.l09_harness_and_loops.harness import Harness, grade, run
from lessons.m08_agents.l09_harness_and_loops.tasks import TASKS, Task

TRIALS = 40


@dataclass(frozen=True)
class Trial:
    task: str
    verdict: str
    log: list[dict]


# region: evaluate
def evaluate(harness: Harness, tasks: Sequence[Task] = TASKS, trials: int = TRIALS) -> list[Trial]:
    """Every task, many times. Trial n rolls the same dice for every harness."""
    results = []
    for task in tasks:
        for n in range(trials):
            project, log = run(task, harness, random.Random(f"{task.name}/{n}"))
            results.append(Trial(task.name, grade(project, task), log))
    return results


def interval(passes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """The 95% Wilson interval: the pass rates that would explain this result well."""
    p = passes / n
    middle = p + z * z / (2 * n)
    spread = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    return (middle - spread) / (1 + z * z / n), (middle + spread) / (1 + z * z / n)


# endregion


# region: compare
def compare(before: Sequence[Trial], now: Sequence[Trial]) -> tuple[int, int, float]:
    """Runs that only the new harness passed, runs that only the old one passed, and a p-value.

    The p-value (a sign test) answers: if both harnesses were equally good, how often would the
    runs that changed split at least this unevenly?
    """
    pairs = [(a.verdict == "pass", b.verdict == "pass") for a, b in zip(before, now, strict=True)]
    better, worse = pairs.count((False, True)), pairs.count((True, False))
    changed = better + worse
    tail = sum(comb(changed, k) for k in range(min(better, worse) + 1)) / 2**changed
    return better, worse, min(1.0, 2 * tail)


# endregion


def all_harnesses() -> list[Harness]:
    """The eight on/off combinations."""
    return [Harness(*switches) for switches in product((False, True), repeat=3)]


def name(harness: Harness) -> str:
    """For example "101": instructions, no feedback, protected tests."""
    return "".join(
        str(int(on)) for on in (harness.instructions, harness.feedback, harness.protect_tests)
    )


def main() -> None:
    print("instr feedback protect   passed        95% interval  calls/run  failures")
    for harness in all_harnesses():
        results = evaluate(harness)
        passed = sum(r.verdict == "pass" for r in results)
        low, high = interval(passed, len(results))
        calls = sum(len(r.log) for r in results) / len(results)
        failures = Counter(r.verdict for r in results if r.verdict != "pass")
        flags = [
            "yes" if on else "-"
            for on in (harness.instructions, harness.feedback, harness.protect_tests)
        ]
        print(
            f"{flags[0]:<5} {flags[1]:<8} {flags[2]:<7}  {passed:>3}/{len(results)} "
            f"{passed / len(results):>4.0%}  {low:>5.0%} to {high:<4.0%}  {calls:>8.2f}   "
            + ", ".join(f"{reason} {n}" for reason, n in sorted(failures.items()))
        )


if __name__ == "__main__":
    main()
