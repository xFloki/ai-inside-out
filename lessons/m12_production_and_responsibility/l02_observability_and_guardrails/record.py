"""Run the assistant on forty questions with a real model, once, and keep the traces.

    uv run python -m lessons.m12_production_and_responsibility.l02_observability_and_guardrails.record

Answers and timings come from Qwen/Qwen3-0.6B (Apache-2.0) and all-MiniLM-L6-v2 (Apache-2.0)
on your CPU. The result goes to recording.json, which the evaluation and the export read.
"""

from __future__ import annotations

import json
from pathlib import Path

from lessons.common.llm import LocalLLM
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.app import (
    PAGES,
    Assistant,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.questions import (
    QUESTIONS,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.tracer import (
    Tracer,
    to_dicts,
)

FILE = Path(__file__).with_name("recording.json")
EMBEDDER = "sentence-transformers/all-MiniLM-L6-v2"


def main() -> None:
    from sentence_transformers import SentenceTransformer

    embedder = SentenceTransformer(EMBEDDER, device="cpu")

    def embed(texts):
        return embedder.encode(list(texts), normalize_embeddings=True)

    llm = LocalLLM("Qwen/Qwen3-0.6B")
    assistant = Assistant(llm, embed)
    assistant.answer("Hello?", Tracer())  # warm up, so the first trace is a normal one
    traces = []
    for question in QUESTIONS:
        tracer = Tracer()
        answer = assistant.answer(question.text, tracer)
        traces.append(to_dicts(tracer.spans))
        print(f"{traces[-1][-1]['attributes']['support']:.2f} {question.text}\n       {answer}")

    # The repair for the first ticket: delete the outdated page and ask again.
    fixed = Assistant(llm, embed, pages={k: v for k, v in PAGES.items() if k != "refunds-2024"})
    after_fix = fixed.answer(QUESTIONS[0].text, Tracer())
    print(f"without the old page: {after_fix}")
    recording = {"model": llm.model, "embedder": EMBEDDER, "hardware": "4 CPU cores, no GPU"}
    FILE.write_text(
        json.dumps({**recording, "after_fix": after_fix, "traces": traces}, indent=1) + "\n"
    )


if __name__ == "__main__":
    main()
