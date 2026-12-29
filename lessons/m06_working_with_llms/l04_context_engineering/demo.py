"""Replay the support conversation under the four strategies and print what each one costs.

Run it with::

    uv run python -m lessons.m06_working_with_llms.l04_context_engineering.demo

Token counts and summaries are the recorded ones (see ``recorded.py``), so the numbers
are the same as on the lesson page and no model is needed.
"""

from __future__ import annotations

from lessons.m06_working_with_llms.l04_context_engineering.context import (
    RESERVE,
    WINDOW,
    Call,
    keep_everything,
    replay,
    strategies,
)
from lessons.m06_working_with_llms.l04_context_engineering.conversation import FACTS
from lessons.m06_working_with_llms.l04_context_engineering.cost import (
    DEFAULT_PRICES,
    total_cost,
    usage_of,
)
from lessons.m06_working_with_llms.l04_context_engineering.recorded import (
    recorded_counter,
    recorded_summarizer,
)


def print_row(name: str, calls: list[Call]) -> None:
    usage = usage_of(calls)
    sent = sum(u.prompt for u in usage)
    share = sum(u.cached for u in usage) / sent
    print(
        f"{name:<21} {len(usage):>5}/{len(calls)} {sent:>14,} "
        f"{max(u.prompt for u in usage):>8,} "
        f"{total_cost(calls, DEFAULT_PRICES, caching=False):>9.4f} "
        f"{total_cost(calls, DEFAULT_PRICES, caching=True):>8.4f} {share:>10.0%}"
    )


def main() -> None:
    count = recorded_counter()
    print(f"A window of {WINDOW:,} tokens, {RESERVE} of them reserved for the answer.")
    print("Tokens counted with the Qwen3 tokenizer, summaries written by Qwen3-1.7B.")
    print("Dollars at Claude Sonnet 5.6 list prices, read on 2026-12-29.\n")
    print(
        f"{'strategy':<21} {'accepted':>8} {'prompt tokens':>14} {'largest':>8} "
        f"{'no cache':>9} {'cached':>8} {'from cache':>11}"
    )
    unlimited = replay(keep_everything, count=count, window=1_000_000)
    print_row("everything, no limit", unlimited)
    notes: list[str] = []
    for name, strategy in strategies(recorded_summarizer(), count).items():
        calls = replay(strategy, count=count)
        print_row(name, calls)
        for number, call in enumerate(calls, start=1):
            if call.note:
                notes.append(f"{name:<19} before call {number:>2}: {call.note}")
            if call.blind:
                lost = ", ".join(FACTS[i][0] for i in call.blind)
                notes.append(f"{name:<19} call {number:>2} needs a fact that is gone: {lost}")
    print()
    print("\n".join(notes))


if __name__ == "__main__":
    main()
