"""Record the real model's replies for every prompt this lesson sends.

    AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B uv run python -m lessons.m07_rag.l06_advanced_rag.record

This is the slow step (about 15 minutes on 4 CPU cores, no GPU): one call per chunk for
the context sentences and two calls per question. Replies already in the recording are
not asked again. ``export.py`` and the demo then replay the recording.
"""

from __future__ import annotations

from lessons.common.llm import get_llm
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l06_advanced_rag.advanced_rag import PATTERNS, build_experiment
from lessons.m07_rag.l06_advanced_rag.corpus import load_questions
from lessons.m07_rag.l06_advanced_rag.embedder import embed
from lessons.m07_rag.l06_advanced_rag.recorded import RecordedLLM


def main() -> None:
    seed_everything(0)
    llm = RecordedLLM(live=get_llm())
    experiment = build_experiment(embed, llm)
    for question in load_questions():
        for pattern in PATTERNS:
            experiment.run(pattern, question.question)
        print(question.id, flush=True)
    llm.write()
    print(f"{len(llm.replies)} replies in {llm.path}")


if __name__ == "__main__":
    main()
