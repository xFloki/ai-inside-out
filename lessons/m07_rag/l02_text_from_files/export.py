"""Export the data that the "Text from files" page shows.

    uv run python -m lessons.m07_rag.l02_text_from_files.export

Writes to web/public/data/m07_rag/l02_text_from_files/. Running it twice gives identical files.
``pages``: two pages of the PDF as words with positions, and what Python makes of them in every
reading, which the site's port of the code is tested against. ``scores``: the 46 questions.
"""

from __future__ import annotations

import json

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l02_text_from_files import embedder
from lessons.m07_rag.l02_text_from_files.corpus import load_questions
from lessons.m07_rag.l02_text_from_files.evaluate import Embed, count, evaluate, flat
from lessons.m07_rag.l02_text_from_files.pdf import read_pdf
from lessons.m07_rag.l02_text_from_files.record import READINGS, RECORDING, is_right
from lessons.m07_rag.l02_text_from_files.repair import (
    by_column,
    drop_furniture,
    find_compounds,
    join_lines,
    plain_letters,
    read_table,
    to_lines,
)

LESSON = "m07_rag/l02_text_from_files"
SEED = 0
TWO_COLUMNS, TABLE = 3, 24  # positions of the pages "Power system" and "Fault code card"


def build_pages() -> dict:
    pages = plain_letters(read_pdf())
    clean = drop_furniture(pages)
    compounds = find_compounds(clean)
    out = []
    for number, id_ in ((TWO_COLUMNS, "columns"), (TABLE, "table")):
        kept = set(clean[number])
        page = {
            "id": id_,
            "title": max(to_lines(clean[number]), key=lambda line: line.size).text,
            "number": number + 1,
            # x, baseline, right edge, size, and 1 when it belongs to the header or footer
            "words": [
                [w.text, *(round(v, 2) for v in (w.x, w.y, w.right, w.size)), int(w not in kept)]
                for w in pages[number]
            ],
            "expected": {
                "across": [line.text for line in to_lines(pages[number])],
                "columns": [line.text for line in by_column(clean[number])],
                "joined": [b.text for b in join_lines(by_column(clean[number]), compounds)],
            },
        }
        if id_ == "table":
            page["expected"]["table"] = read_table(clean[number])
        out.append(page)
    questions = [
        {"id": q.id, "question": q.question, "evidence": flat(q.evidence)}
        for q in load_questions()
        if q.doc == "04_power_system"
    ]
    return {"width": 420, "height": 595, "pages": out, "questions": questions}


def build_scores(embed: Embed = embedder.embed) -> dict:
    results = evaluate(embed)
    recording = json.loads(RECORDING.read_text("utf-8"))
    questions = {q.id: q for q in load_questions()}
    answers: dict[str, dict] = {}
    for row in recording["answers"]:
        right = is_right(row["id"], row["answer"])
        answers.setdefault(row["id"], {"question": questions[row["id"]].question})[
            row["reading"]
        ] = {"text": row["answer"], "right": right}
    return {
        "n_questions": len(questions),
        "readings": [
            {
                "id": name,
                "chunks": result["chunks"],
                **{k: count(result, k) for k in ("intact", "top3", "page")},
            }
            for name, result in results.items()
        ],
        "model": recording["model"],
        "recorded": recording["recorded"],
        "right": {name: sum(a[name]["right"] for a in answers.values()) for name in READINGS},
        "answers": [{"id": id_, **answer} for id_, answer in answers.items()],
    }


def main() -> None:
    seed_everything(SEED)
    for name, data in (("pages", build_pages()), ("scores", build_scores())):
        print(f"wrote {write_json(LESSON, name, data, seed=SEED)}")


if __name__ == "__main__":
    main()
