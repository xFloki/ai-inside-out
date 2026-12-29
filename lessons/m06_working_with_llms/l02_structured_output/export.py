"""Export the data that the "Structured output" page shows.

    uv run python -m lessons.m06_working_with_llms.l02_structured_output.export

Writes to web/public/data/m06_working_with_llms/l02_structured_output/. Running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m06_working_with_llms.l02_structured_output.structured_output import example

LESSON = "m06_working_with_llms/l02_structured_output"
SEED = 0


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    rng = seed_everything(SEED)
    x = rng.normal(size=8)
    return {"x": x, "y": example(x)}  # TODO(scaffold): export what the piece really shows


def main() -> None:
    path = write_json(LESSON, "example", build(), seed=SEED)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
