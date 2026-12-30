"""Export the data that the page shows.

    uv run python -m lessons.m15_ai_engineering.l05_calls_that_hold.export

    storm    every request of the simulated rush, for five ways to try again
    tasks    22 recorded agent tasks: what every call cost at the price of Claude Opus 5.6
    prices   the price list and the size of the night job

Running it twice gives identical files.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.m15_ai_engineering.l05_calls_that_hold import budget, storm

LESSON = "m15_ai_engineering/l05_calls_that_hold"


def build_storm() -> dict:
    strategies = []
    for strategy in storm.STRATEGIES:
        run, mean = storm.simulate(strategy), storm.average(strategy)
        strategies.append(
            {
                "id": strategy.id,
                "label": strategy.label,
                "answered": run.answered,
                "sent": run.sent,
                "end": round(run.end, 2),
                "mean_answered": round(mean["answered"], 1),
                "events": [[round(at, 2), who, int(ok)] for at, who, ok in run.events],
            }
        )
    return {
        "requests": storm.REQUESTS,
        "tries": storm.TRIES,
        "rate": storm.RATE,
        "size": storm.SIZE,
        "strategies": strategies,
    }


def under_cap(tasks: list[budget.Task], cents: int) -> dict:
    """What the page's own code has to reproduce."""
    runs = [(task, *budget.run_with_cap(task, cents / 100)) for task in tasks]
    done = [task for task, made, _ in runs if made == len(task.calls)]
    return {
        "cents": cents,
        "spent": round(sum(spent for *_, spent in runs), 6),
        "stopped": len(tasks) - len(done),
        "right": sum(task.right for task in done),
    }


def build_tasks() -> dict:
    tasks = sorted(budget.load_tasks(), key=lambda task: task.cost())
    return {
        "price": asdict(budget.OPUS),
        "tasks": [
            {"question": t.question, "right": t.right, "calls": [list(c) for c in t.calls]}
            for t in tasks
        ],
        "caps": [under_cap(tasks, cents) for cents in range(2, 13)],
    }


def build_prices() -> dict:
    return {
        "prices": {name: asdict(price) for name, price in budget.PRICES.items()},
        "batch": budget.BATCH,
        "night": asdict(budget.Night()),
        "bills": [
            {
                "model": name,
                "batch": batch,
                "cache": cache,
                "total": round(budget.night_bill(budget.Night(), price, batch, cache)["total"], 6),
            }
            for name, price in budget.PRICES.items()
            for batch in (False, True)
            for cache in (False, True)
        ],
    }


def main() -> None:
    write_json(LESSON, "storm", build_storm(), seed=storm.SEED)
    write_json(LESSON, "tasks", build_tasks(), seed=0)
    write_json(LESSON, "prices", build_prices(), seed=0)


if __name__ == "__main__":
    main()
