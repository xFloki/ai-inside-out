"""Ask the Skerra Station handbook a question and watch every step of the pipeline.

    uv run python -m lessons.m07_rag.l01_rag_from_scratch.demo
    uv run python -m lessons.m07_rag.l01_rag_from_scratch.demo "Who is the Boat Master?"
    AIO_LLM=local uv run python -m lessons.m07_rag.l01_rag_from_scratch.demo     # real answer

Retrieval always runs for real (the embedding model is a 90 MB download on first use; pass
``--toy`` to use the word-counting embedder instead). Generation needs a language model:
without ``AIO_LLM`` the demo stops after showing the prompt it would have sent.
"""

from __future__ import annotations

import os
import sys

from lessons.common.llm import ScriptedLLM, get_llm
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l01_rag_from_scratch.corpus import load_documents, load_questions
from lessons.m07_rag.l01_rag_from_scratch.embedder import embed, toy_embed
from lessons.m07_rag.l01_rag_from_scratch.evaluate import hit_rate
from lessons.m07_rag.l01_rag_from_scratch.rag import CHUNK_SIZE, RAG

DEFAULT_QUESTION = "How near may I go to a baby seal?"
NO_MODEL = (
    "(no language model configured: set AIO_LLM=local to generate an answer from this prompt)"
)


def main() -> None:
    seed_everything(0)
    arguments = [a for a in sys.argv[1:] if a != "--toy"]
    question = arguments[0] if arguments else DEFAULT_QUESTION
    embedder = toy_embed if "--toy" in sys.argv else embed

    backend = os.environ.get("AIO_LLM", "scripted")
    llm = ScriptedLLM(default=NO_MODEL) if backend == "scripted" else get_llm(backend)

    documents = load_documents()
    rag = RAG(documents, embedder, llm)
    n_chunks, dim = rag.vectors.shape
    print(f"Indexed {len(documents)} documents as {n_chunks} chunks of up to {CHUNK_SIZE} words.")
    print(f"Each chunk is a vector of {dim} numbers.\n")

    answer = rag.answer(question)
    print(f"Question: {question}\n")
    print("Retrieved (cosine similarity, document, start of the chunk):")
    for rank, (chunk, score) in enumerate(zip(answer.chunks, answer.scores), start=1):
        preview = " ".join(chunk.text.split())[:60]
        print(f"  {rank}. {score:.3f}  {chunk.title:<28} {preview}...")
    print(f"\nPrompt sent to the model ({len(answer.prompt.split())} words):\n")
    print("\n".join("  | " + line for line in answer.prompt.splitlines()))
    print(f"\nAnswer [{llm.model}]:\n  {answer.text}\n")

    questions = load_questions()
    vectors = embedder([q.question for q in questions])
    rates = {k: hit_rate(questions, rag.chunks, rag.vectors, vectors, k) for k in (1, 4, 10)}
    answerable = sum(q.evidence is not None for q in questions)
    print(f"Retrieval over the {answerable} answerable questions of the question set:")
    print("  " + ", ".join(f"hit rate at {k} = {rate:.0%}" for k, rate in rates.items()))


if __name__ == "__main__":
    main()
