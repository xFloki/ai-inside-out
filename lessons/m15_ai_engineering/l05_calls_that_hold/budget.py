"""What a call costs, what a night of calls costs, and a cap that is checked before the money is spent."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

RECORDED = Path(__file__).parent / "recorded" / "agent_calls.json"


@dataclass(frozen=True)
class Price:
    """Dollars per million tokens."""

    input: float
    output: float
    cache_write: float  # storing the start of a prompt for 5 minutes
    cache_read: float


# platform.claude.com/docs/en/about-claude/pricing, read on 30 December 2026.
# Haiku 5.5 costs five times as much for prompts over 100,000 tokens.
PRICES = {
    "Claude Opus 5.6": Price(4.0, 20.0, 5.0, 0.20),
    "Claude Sonnet 5.6": Price(2.0, 10.0, 2.5, 0.10),
    "Claude Haiku 5.5": Price(0.10, 0.50, 0.125, 0.01),
}
OPUS = PRICES["Claude Opus 5.6"]
BATCH = 0.5  # a batch costs half


# region: cost
def cost(price: Price, input_tokens: int, output_tokens: int) -> float:
    """Dollars for one call."""
    read = input_tokens * price.input
    written = output_tokens * price.output
    return (read + written) / 1_000_000


# endregion


# region: budget
class Budget:
    """The most one task may spend."""

    def __init__(self, cap: float):
        self.cap, self.spent = cap, 0.0

    def allows(self, price, input_tokens: int, max_tokens: int) -> bool:
        worst = cost(price, input_tokens, max_tokens)
        return self.spent + worst <= self.cap

    def pay(self, price, input_tokens: int, output_tokens: int):
        self.spent += cost(price, input_tokens, output_tokens)


# endregion


@dataclass(frozen=True)
class Task:
    question: str
    right: bool
    calls: list[tuple[int, int, int]]  # (input tokens, output tokens, max_tokens)

    def cost(self, price: Price = OPUS) -> float:
        return sum(cost(price, read, written) for read, written, _ in self.calls)


def load_tasks() -> list[Task]:
    stored = json.loads(RECORDED.read_text(encoding="utf-8"))["tasks"]
    return [Task(t["question"], t["right"], [tuple(c) for c in t["calls"]]) for t in stored]


def run_with_cap(task: Task, cap: float, price: Price = OPUS) -> tuple[int, float]:
    """Replay a recorded task under a cap. Returns the calls it could make and the dollars spent."""
    budget = Budget(cap)
    for made, (read, written, max_tokens) in enumerate(task.calls):
        if not budget.allows(price, read, max_tokens):
            return made, budget.spent
        budget.pay(price, read, written)
    return len(task.calls), budget.spent


def loop_cost(calls: int, first: int, growth: int, price: Price = OPUS) -> float:
    """Dollars to read the prompts of a loop whose every call sends all that came before."""
    return sum(cost(price, first + growth * i, 0) for i in range(calls))


@dataclass(frozen=True)
class Night:
    """The same job many times: shared instructions, one message, one answer. Sizes in tokens."""

    messages: int = 1000
    shared: int = 3000
    own: int = 200
    answer: int = 150


def night_bill(
    night: Night, price: Price, batch: bool = False, cache: bool = False, hits: float | None = None
) -> dict:
    """Dollars for a whole night, by part.

    With a cache, the first call writes it and the rest read it, unless ``hits`` says which share
    of the calls finds it. Every call that does not find it writes it again.
    """
    n, million = night.messages, 1_000_000
    shared = n * night.shared * price.input
    if cache:
        found = n - 1 if hits is None else n * hits
        shared = night.shared * ((n - found) * price.cache_write + found * price.cache_read)
    parts = {
        "shared": shared / million,
        "own": n * night.own * price.input / million,
        "answer": n * night.answer * price.output / million,
    }
    if batch:
        parts = {name: dollars * BATCH for name, dollars in parts.items()}
    return {**parts, "total": sum(parts.values())}
