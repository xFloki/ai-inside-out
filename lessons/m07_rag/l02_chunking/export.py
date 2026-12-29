"""Export the data that the "Chunking" page shows.

    uv run python -m lessons.m07_rag.l02_chunking.export

Writes to web/public/data/m07_rag/l02_chunking/. Running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l02_chunking.chunking import example

LESSON = "m07_rag/l02_chunking"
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
