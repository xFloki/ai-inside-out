"""Record what a real language model answers, with and without retrieval.

The page replays these answers; nothing on it was written by hand. For each preset
question the model is asked twice: once *closed-book* (told that it answers questions about the station, but no excerpts) and once
*with retrieval* (the prompt built by ``rag.py`` from the top chunks).

    uv run python -m lessons.m07_rag.l01_rag_from_scratch.record

Takes about five minutes on 4 CPU cores with the default model, Qwen3-1.7B (Apache-2.0,
about 4 GB download on first use). Set ``AIO_LOCAL_MODEL`` to record with another model.
The result is written to ``recorded_answers.json`` next to this file and committed, so
``export.py`` and the tests never need a language model.
"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

from lessons.common.llm import Message, get_llm
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l01_rag_from_scratch.corpus import load_documents, load_questions
from lessons.m07_rag.l01_rag_from_scratch.embedder import MODEL_NAME, embed
from lessons.m07_rag.l01_rag_from_scratch.rag import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    RAG,
    SYSTEM,
    TOP_K,
)

RECORDING = Path(__file__).parent / "recorded_answers.json"
DEFAULT_MODEL = "Qwen/Qwen3-1.7B"
MAX_TOKENS = 120

#: The questions the page offers: eight that retrieval gets right, two it gets wrong
#: (q06, q27) and the two the handbook cannot answer (q47, q48).
PRESET_QUESTIONS = (
    "q13",
    "q01",
    "q19",
    "q20",
    "q28",
    "q22",
    "q31",
    "q41",
    "q06",
    "q27",
    "q47",
    "q48",
)

#: The closed-book system prompt: the same role, but no excerpts and no way out.
CLOSED_BOOK_SYSTEM = (
    "You answer questions about Skerra Station, a marine research station. "
    "Answer in one or two sentences."
)


def main() -> None:
    seed_everything(0)
    model = os.environ.get("AIO_LOCAL_MODEL", DEFAULT_MODEL)
    llm = get_llm("local", model=model)
    rag = RAG(load_documents(), embed, llm)
    questions = {question.id: question for question in load_questions()}

    answers = []
    for question_id in PRESET_QUESTIONS:
        question = questions[question_id].question
        closed_book = llm.chat(
            [Message.system(CLOSED_BOOK_SYSTEM), Message.user(question)], max_tokens=MAX_TOKENS
        )
        with_retrieval = rag.answer(question)
        answers.append(
            {
                "id": question_id,
                "question": question,
                "closed_book": closed_book.text.strip(),
                "rag": with_retrieval.text,
                "rag_prompt": with_retrieval.prompt,
            }
        )
        print(f"{question_id} {question}")
        print(f"   closed-book: {answers[-1]['closed_book']}")
        print(f"   with RAG:    {answers[-1]['rag']}\n")

    recording = {
        "model": model,
        "recorded": date.today().isoformat(),
        "settings": {"temperature": 0.0, "max_tokens": MAX_TOKENS, "thinking": False},
        "embedder": MODEL_NAME,
        "retrieval": {"chunk_size": CHUNK_SIZE, "chunk_overlap": CHUNK_OVERLAP, "top_k": TOP_K},
        "system": SYSTEM,
        "closed_book_system": CLOSED_BOOK_SYSTEM,
        "answers": answers,
    }
    RECORDING.write_text(json.dumps(recording, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(f"wrote {RECORDING}")


if __name__ == "__main__":
    main()
