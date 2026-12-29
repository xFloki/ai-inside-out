"""Choose a model with your own messages: measure every candidate, keep what passes, take the cheapest.

    measure   run the candidate on the messages and count what is right
    choose    drop what misses the bar or does not fit, then take the fastest
    compare   where do two candidates disagree? The total hides it
    cascade   ask the small model first, and the large one only when the small one is unsure

Run the demo from the repository root. It reads the recorded answers, so it needs no model:

    uv run python -m lessons.m15_ai_engineering.l01_choosing_a_model.choosing_a_model
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass, replace
from math import inf
from statistics import mean, median

from lessons.m15_ai_engineering.l01_choosing_a_model.candidates import CANDIDATES, RECORDED
from lessons.m15_ai_engineering.l01_choosing_a_model.messages import QUEUES, SETS, Message

BAR = 36  # right answers needed, decided before looking at any result


@dataclass(frozen=True)
class Answer:
    """What a model said about one message, how sure it was and how long it took."""

    queue: str
    confidence: float  # the probability of the first token it wrote
    ms: float


# region: measure
@dataclass(frozen=True)
class Result:
    model: str
    right: int
    ms: float  # the typical time of one message
    memory_mb: int


def measure(
    model: str,
    answers: list[Answer],
    messages: Iterable[Message],
    memory_mb: int,
) -> Result:
    pairs = zip(answers, messages, strict=True)
    right = sum(a.queue == m.queue for a, m in pairs)
    ms = median(a.ms for a in answers)
    return Result(model, right, ms, memory_mb)


# endregion


# region: choose
def choose(
    results: list[Result],
    bar: int,
    max_memory_mb: float = inf,
) -> Result | None:
    """The fastest that clears the bar and fits, if any."""
    fits = [r for r in results if r.memory_mb <= max_memory_mb]
    passing = [r for r in fits if r.right >= bar]
    return min(passing, key=lambda r: r.ms, default=None)


# endregion


# region: compare
def compare(a: list[Answer], b: list[Answer], messages: Iterable[Message]) -> tuple[int, int]:
    """How many messages only ``a`` gets right, and how many only ``b`` does."""
    only_a = only_b = 0
    for x, y, message in zip(a, b, messages, strict=True):
        only_a += x.queue == message.queue != y.queue
        only_b += y.queue == message.queue != x.queue
    return only_a, only_b


# endregion


# region: cascade
def cascade(
    small: list[Answer],
    large: list[Answer],
    threshold: float,
) -> list[Answer]:
    """Keep the small model's answer when it is sure enough."""
    answers = []
    for first, second in zip(small, large, strict=True):
        if first.confidence >= threshold:
            answers.append(first)
        else:  # ask the large model too, and pay for both
            ms = first.ms + second.ms
            answers.append(replace(second, ms=ms))
    return answers


# endregion


def average_ms(answers: list[Answer]) -> float:
    return mean(a.ms for a in answers)


def recorded() -> dict:
    """The saved run of every candidate on every message (see ``record.py``)."""
    lines = RECORDED.read_text(encoding="utf-8").splitlines()
    return {run["model"]: run for run in map(json.loads, lines)}


def read_answers(run: dict, prompt: str, name: str) -> list[Answer]:
    """One recorded run as answers. Anything but a queue name counts as no answer."""
    return [
        Answer(
            row["output"].strip() if row["output"].strip() in QUEUES else "",
            row["first"][0][1],
            row["ms"],
        )
        for row in run["runs"][prompt][name]
    ]


def results(data: dict, name: str, prompt: str = "definitions") -> list[Result]:
    return [
        measure(c.name, read_answers(data[c.id], prompt, name), SETS[name], data[c.id]["memory_mb"])
        for c in CANDIDATES
        if c.id in data
    ]


def main() -> None:
    data = recorded()
    plain, mixed = results(data, "plain"), results(data, "mixed")
    print(f"{'model':<16} {'plain':>5} {'mixed':>5}  {'per message':>11}  {'memory':>7}")
    for p, m in zip(plain, mixed, strict=True):
        print(
            f"{p.model:<16} {p.right:>5} {m.right:>5}  {m.ms:>8.0f} ms  {m.memory_mb / 1000:>4.1f} GB"
        )
    for name, found in (("plain", plain), ("mixed", mixed)):
        pick = choose(found, BAR)
        print(f"\nBar of {BAR} on the {name} messages: {pick.model if pick else 'nobody'}")


if __name__ == "__main__":
    main()
