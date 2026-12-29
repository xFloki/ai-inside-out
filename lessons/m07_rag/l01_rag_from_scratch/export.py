"""Export the data that the "RAG from scratch" page shows.

    uv run python -m lessons.m07_rag.l01_rag_from_scratch.export

Writes to web/public/data/m07_rag/l01_rag_from_scratch/. Running it twice gives identical files.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.m07_rag.l01_rag_from_scratch.corpus import load_documents, load_questions

LESSON = "m07_rag/l01_rag_from_scratch"
SEED = 0


def build_corpus() -> dict:
    """The handbook and its questions. The other lessons of the module read this file."""
    return {
        "documents": [asdict(d) for d in load_documents()],
        "questions": [asdict(q) for q in load_questions()],
    }


def main() -> None:
    path = write_json(LESSON, "corpus", build_corpus(), seed=SEED)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
