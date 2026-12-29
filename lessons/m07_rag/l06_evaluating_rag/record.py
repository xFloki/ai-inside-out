"""Record the real model's replies for every prompt this lesson sends.

    AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B uv run python -m lessons.m07_rag.l06_evaluating_rag.record

This is the slow step (about 15 minutes on 4 CPU cores, no GPU): for each of the 5
systems and 48 questions, one answer, one verdict per sentence of the answer and one
verdict on correctness, then the check of the judge itself. ``export.py`` and the demo then replay the recording.
"""

from __future__ import annotations

from lessons.common.llm import get_llm
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l06_evaluating_rag.corpus import build_chunks, load_documents
from lessons.m07_rag.l06_evaluating_rag.embedder import embed, toy_embed
from lessons.m07_rag.l06_evaluating_rag.evaluating_rag import SYSTEMS, check_judge, evaluate
from lessons.m07_rag.l06_evaluating_rag.recorded import RecordedLLM


def main() -> None:
    seed_everything(0)
    llm = RecordedLLM(live=get_llm())
    results = {}
    for system in SYSTEMS:
        results |= evaluate((system,), {"dense": embed, "lexical": toy_embed}, llm)
        print(system.id, len(llm.replies), flush=True)
    chunks = build_chunks(load_documents())
    check_judge(results["closed_book"], results["dense_k3"], 3, chunks, llm)
    llm.write()
    print(f"{len(llm.replies)} replies in {llm.path}")


if __name__ == "__main__":
    main()
