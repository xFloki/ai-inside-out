"""Record the real model's replies for every prompt this lesson sends.

Start a llama.cpp server with an open model, then run this file:

    llama-server --jinja -m gemma-4-E4B-it-Q4_K_M.gguf --port 8177 -c 4096 --reasoning off
    AIO_OPENAI_BASE_URL=http://127.0.0.1:8177/v1 AIO_OPENAI_MODEL=gemma-4-E4B-it-Q4_K_M \
        uv run python -m lessons.m07_rag.l10_graph_rag.record

Replies already in the recording are not asked again, so the run can be stopped and restarted.
"""

from __future__ import annotations

from lessons.common.llm import OpenAICompatibleLLM
from lessons.m07_rag.l10_graph_rag.corpus import load_chunks, load_questions
from lessons.m07_rag.l10_graph_rag.embedder import embed
from lessons.m07_rag.l10_graph_rag.extract import extract
from lessons.m07_rag.l10_graph_rag.hybrid import HybridSearch
from lessons.m07_rag.l10_graph_rag.loop import search_twice
from lessons.m07_rag.l10_graph_rag.recorded import RecordedLLM


def main() -> None:
    llm = RecordedLLM(live=OpenAICompatibleLLM())
    chunks = load_chunks()
    for number, chunk in enumerate(chunks):
        facts = extract(chunk, number, llm)
        print(f"{chunk.id}: {len(facts)} facts", flush=True)
    hybrid = HybridSearch([chunk.search_text for chunk in chunks], embed)
    for question in load_questions():
        print(f"{question.id}: {search_twice(question.question, hybrid, llm)[1]}", flush=True)


if __name__ == "__main__":
    main()
