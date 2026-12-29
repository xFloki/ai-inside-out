"""HyDE with real libraries: sentence-transformers for the vectors and the search.

    AIO_LLM=local uv run python -m lessons.m07_rag.l05_advanced_rag.with_libraries

The pattern is three calls: generate, encode, search. Any chat model works for the first
one; this script takes it from ``get_llm()`` (set ``AIO_LLM`` to ``local``, ``openai`` or
``anthropic``; the default replays the recorded Qwen3-1.7B replies).
"""

from __future__ import annotations

import os

from lessons.common.llm import get_llm
from lessons.m07_rag.l05_advanced_rag.advanced_rag import HYDE_PROMPT, HYDE_SYSTEM
from lessons.m07_rag.l05_advanced_rag.corpus import build_chunks, load_documents
from lessons.m07_rag.l05_advanced_rag.recorded import RecordedLLM


def main() -> None:
    from sentence_transformers import SentenceTransformer, util

    llm = get_llm() if os.environ.get("AIO_LLM") else RecordedLLM()
    chunks = build_chunks(load_documents())
    question = "How is electricity kept for the hours of darkness?"

    # region: library
    encoder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    chunk_vectors = encoder.encode([c.text for c in chunks], normalize_embeddings=True)

    passage = llm.complete(HYDE_PROMPT.format(question=question), system=HYDE_SYSTEM, max_tokens=80)
    hits = util.semantic_search(encoder.encode(passage), chunk_vectors, top_k=5)[0]
    # endregion

    print(f"question: {question}\nmade-up answer: {passage}\n")
    for hit in hits:
        print(f"{hit['score']:.2f}  {chunks[hit['corpus_id']].text[:90]}")


if __name__ == "__main__":
    main()
