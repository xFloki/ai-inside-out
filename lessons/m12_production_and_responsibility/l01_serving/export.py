"""Export the data that the "Serving" page shows.

    uv run python -m lessons.m12_production_and_responsibility.l01_serving.export

Writes to web/public/data/m12_production_and_responsibility/l01_serving/. Running it twice
gives identical files: the timings come from measurements.json, which measure.py wrote once.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m12_production_and_responsibility.l01_serving.serving import (
    MEASURED,
    make_requests,
    serve_continuous,
    serve_static,
    summarize,
)

LESSON = "m12_production_and_responsibility/l01_serving"
SEED = 0
N_REQUESTS = 30
CASES = [(2.0, 6), (0.4, 1), (4.0, 8), (1.0, 3)]  # (requests per second, slots)


def build() -> dict:
    """The page runs the simulator itself, so it needs the inputs and a few answers to check."""
    cases = []
    for per_second, slots in CASES:
        case = {"per_second": per_second, "slots": slots}
        for name, serve in (("static", serve_static), ("continuous", serve_continuous)):
            requests = make_requests(seed_everything(SEED), N_REQUESTS, per_second)
            serve(requests, slots)
            case[name] = {
                "summary": summarize(requests, slots),
                "slot": [r.slot for r in requests],
                "end": [round(r.end, 1) for r in requests],
            }
        cases.append(case)
    requests = make_requests(seed_everything(SEED), N_REQUESTS, per_second=1.0)
    return {
        "measured": MEASURED,
        "requests": [[r.arrival, r.prompt_tokens, r.answer_tokens] for r in requests],
        "cases": cases,
    }


def main() -> None:
    print(f"wrote {write_json(LESSON, 'serving', build(), seed=SEED)}")


if __name__ == "__main__":
    main()
