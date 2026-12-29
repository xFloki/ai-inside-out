"""Ask a real language model the 46 questions twice: from scrambled pages and from repaired ones.

The two runs differ only in the text that was indexed. Same questions, same embedding model, same
4 best chunks, same prompt, temperature 0. The answers go to ``recorded_answers.json``, which is
committed, so nothing else in the lesson needs a language model.

    uv run python -m lessons.m07_rag.l02_text_from_files.record

About 15 minutes on 4 CPU cores with Qwen3-1.7B (Apache-2.0, 4 GB download on first use).
It saves after every answer and skips what is already there.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import numpy as np

from lessons.common.llm import Message, get_llm
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l02_text_from_files.corpus import load_questions
from lessons.m07_rag.l02_text_from_files.embedder import embed
from lessons.m07_rag.l02_text_from_files.evaluate import readings, windows

RECORDING = Path(__file__).parent / "recorded_answers.json"
MODEL = "Qwen/Qwen3-1.7B"
READINGS = ("across", "headings")
TOP_K = 4
MAX_TOKENS = 80
SYSTEM = (
    "You answer questions about Skerra Station, a marine research station. Use only the "
    "handbook excerpts in the user's message. If they do not contain the answer, say that the "
    "handbook does not say."
)

# What an answer must contain to count as right. A "|" separates spellings of the same fact.
FACTS = {
    "q01": ["generator", "fail|not start|did not start"],
    "q02": ["breaker", "technical officer"],
    "q03": ["osmosis|conductivity", "shut|800"],
    "q04": ["hydrophone"],
    "q05": ["600"],
    "q06": ["backup"],
    "q07": ["coffee"],
    "q08": ["working"],
    "q09": ["station|skr", "year", "initial", "number"],
    "q10": ["200"],
    "q11": ["trap", "ferry|three weeks|3 weeks"],
    "q12": ["dive locker"],
    "q13": ["2 hours|two hours", "15"],
    "q14": ["wednesday", "sunday"],
    "q15": ["headland|cairn"],
    "q16": ["30"],
    "q17": ["battery"],
    "q18": ["matteo|ferrant"],
    "q19": ["50"],
    "q20": ["300"],
    "q21": ["18"],
    "q22": ["flagpole"],
    "q23": ["2009"],
    "q24": ["1.1"],
    "q25": ["solvang", "1987"],
    "q26": ["85"],
    "q27": ["40"],
    "q28": ["25"],
    "q29": ["green"],
    "q30": ["four hours|4 hours"],
    "q31": ["35"],
    "q32": ["65"],
    "q33": ["30 minutes", "sunset"],
    "q34": ["cancel"],
    "q35": ["24"],
    "q36": ["18:00", "before"],
    "q37": ["catriona|bell"],
    "q38": ["second week", "september"],
    "q39": ["20"],
    "q40": ["two years|2 years"],
    "q41": ["19:00"],
    "q42": ["16"],
    "q43": ["08:00|8:00"],
    "q44": ["four minutes|4 minutes"],
    "q45": ["duty officer"],
    "q46": ["50"],
}


def is_right(question_id: str, answer: str) -> bool:
    """A strict and simple judge: every fact must appear in the answer."""
    text = " ".join(answer.lower().split())
    return all(
        any(re.search(rf"\b{re.escape(spelling)}", text) for spelling in fact.split("|"))
        for fact in FACTS[question_id]
    )


def build_prompt(question: str, chunks: list[str]) -> str:
    excerpts = "\n\n".join(f"[{i}] {chunk}" for i, chunk in enumerate(chunks, 1))
    return (
        f"Handbook excerpts:\n\n{excerpts}\n\nQuestion: {question}\n"
        "Answer in one or two sentences, using only the excerpts."
    )


def main() -> None:
    seed_everything(0)
    llm = get_llm("local", model=MODEL)
    pages = readings()
    done = json.loads(RECORDING.read_text("utf-8"))["answers"] if RECORDING.exists() else []
    seen = {(row["id"], row["reading"]) for row in done}
    questions = load_questions()
    asked = embed([q.question for q in questions])
    for name in READINGS:
        index = [chunk for page in pages[name] for chunk in windows(page)]
        vectors = embed(index)
        for q, similarity in zip(questions, asked @ vectors.T):
            if (q.id, name) in seen:
                continue
            chunks = [index[i] for i in np.argsort(-similarity, kind="stable")[:TOP_K]]
            messages = [Message.system(SYSTEM), Message.user(build_prompt(q.question, chunks))]
            answer = llm.chat(messages, max_tokens=MAX_TOKENS).text.strip()
            done.append({"id": q.id, "reading": name, "answer": answer})
            print(name, q.id, "right" if is_right(q.id, answer) else "WRONG", answer, flush=True)
            recording = {
                "model": MODEL,
                "recorded": date.today().isoformat(),
                "settings": {"temperature": 0.0, "max_tokens": MAX_TOKENS, "top_k": TOP_K},
                "system": SYSTEM,
                "answers": done,
            }
            RECORDING.write_text(
                json.dumps(recording, indent=1, ensure_ascii=False) + "\n", "utf-8"
            )


if __name__ == "__main__":
    main()
