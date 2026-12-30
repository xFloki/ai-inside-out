"""Print the numbers of the lesson.

uv run python -m lessons.m15_ai_engineering.l05_calls_that_hold.demo
"""

from __future__ import annotations

from lessons.m15_ai_engineering.l05_calls_that_hold.budget import (
    OPUS,
    Night,
    load_tasks,
    night_bill,
    run_with_cap,
)
from lessons.m15_ai_engineering.l05_calls_that_hold.storm import STRATEGIES, average, simulate


def main() -> None:
    print("40 requests at once, 2 per second allowed, 6 tries each")
    print(f"{'try again':<18}{'answered':>9}{'sent':>6}{'last at':>9}   mean answered, 200 runs")
    for s in STRATEGIES:
        storm = simulate(s)
        row = f"{s.label:<18}{storm.answered:>9}{storm.sent:>6}{storm.end:>7.1f} s"
        print(f"{row}{average(s)['answered']:>10.1f}")

    tasks = load_tasks()
    print(f"\n{len(tasks)} recorded agent tasks at the price of Claude Opus 5.6")
    print(f"{'cap per task':<14}{'spent':>8}{'stopped':>9}{'right answers kept':>20}")
    for cap in (0.02, 0.04, 0.06, 0.08, 0.10):
        runs = [(t, *run_with_cap(t, cap)) for t in tasks]
        done = [t for t, made, _ in runs if made == len(t.calls)]
        spent = sum(dollars for *_, dollars in runs)
        kept = f"{sum(t.right for t in done)} of {sum(t.right for t in tasks)}"
        print(f"${cap:<13.2f}{'$' + format(spent, '.2f'):>8}{len(tasks) - len(done):>9}{kept:>20}")

    print("\nA night of 1,000 messages with Claude Opus 5.6")
    for batch, cache in ((False, False), (True, False), (False, True), (True, True)):
        name = " + ".join([n for n, on in (("batch", batch), ("cache", cache)) if on]) or "as is"
        print(f"{name:<16}${night_bill(Night(), OPUS, batch, cache)['total']:.2f}")
    for hits in (0.98, 0.30):
        total = night_bill(Night(), OPUS, batch=True, cache=True, hits=hits)["total"]
        print(f"  {hits:.0%} hits      ${total:.2f}")


if __name__ == "__main__":
    main()
