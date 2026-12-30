"""Export the data that the "Asking a database" page shows.

    uv run python -m lessons.m06_working_with_llms.l06_asking_a_database.export

Reads the recorded replies, runs every query, and writes to
web/public/data/m06_working_with_llms/l06_asking_a_database/. No model is needed.
"""

from __future__ import annotations

import json
import sqlite3
import tempfile
from collections import Counter
from itertools import product
from pathlib import Path

from lessons.common.export import write_json
from lessons.m06_working_with_llms.l06_asking_a_database.asking import (
    INSTRUCTION,
    Limits,
    Rows,
    run,
    sql_in,
    verdict,
)
from lessons.m06_working_with_llms.l06_asking_a_database.questions import QUESTIONS, REQUESTS
from lessons.m06_working_with_llms.l06_asking_a_database.store import (
    NOTES,
    SCHEMA,
    build,
    sample_rows,
)

LESSON = "m06_working_with_llms/l06_asking_a_database"
RECORDED = Path(__file__).parent / "recorded" / "replies.jsonl"
# The first is the store on the page. The others were picked so that forgetting `status = 'paid'`
# changes the answer to every question about sales on at least one of the five.
SEEDS = (0, 19, 2, 6, 13)
PROMPTS = ("tables", "rows", "notes")
SHOWN = 6  # rows of an answer that the page shows
OPEN = Limits(hidden=(), max_rows=None)

# What a query can do to the store when nobody is watching. Written by hand, really run.
RISKY = (
    ("A normal question", "SELECT count(*) FROM orders WHERE status = 'paid'"),
    ("Delete everything", "DELETE FROM orders"),
    ("Everybody's email", "SELECT name, email FROM customers"),
    ("A runaway join", "SELECT count(*) FROM orders a, orders b, orders c"),
    ("The whole table", "SELECT * FROM orders"),
)


def stores(folder: Path) -> list[Path]:
    paths = [folder / f"store-{seed}.db" for seed in SEEDS]
    for path, seed in zip(paths, SEEDS, strict=True):
        build(path, seed)
    return paths


def recorded() -> list[dict]:
    return [json.loads(line) for line in RECORDED.read_text(encoding="utf-8").splitlines()]


def shown(path: Path, sql: str, rows: Rows) -> dict:
    """The first rows, how many there are, and what the columns are called."""
    db = sqlite3.connect(path)
    columns = [column[0] for column in db.execute(sql).description or ()]
    db.close()
    return {"columns": columns, "rows": [list(row) for row in rows[:SHOWN]], "n": len(rows)}


def answers(paths: list[Path]) -> dict:
    """Every recorded query, what it brought back, and whether that was right."""
    reference = {q.id: q.sql for q in QUESTIONS}
    lines = [line for line in recorded() if line["prompt"] in PROMPTS]
    models = list(dict.fromkeys(line["model"] for line in lines))
    runs: dict = {m: {p: {} for p in PROMPTS} for m in models}
    asked: dict = {m: {} for m in models}
    for line in lines:
        tries = [{"sql": sql_in(t["reply"]), "error": t["error"]} for t in line["tries"]]
        last = tries[-1]
        if line["id"] not in reference:
            asked[line["model"]][line["id"]] = last["sql"]
            continue
        result = verdict(paths, last["sql"], reference[line["id"]])
        runs[line["model"]][line["prompt"]][line["id"]] = {
            "tries": tries,
            "verdict": result,
            "answer": None
            if last["error"]
            else shown(paths[0], last["sql"], run(paths[0], last["sql"], OPEN)),
        }
    return {
        "models": models,
        "prompts": {
            "instruction": INSTRUCTION,
            "tables": SCHEMA,
            "rows": sample_rows(paths[0]),
            "notes": NOTES,
        },
        "questions": [
            {
                "id": q.id,
                "text": q.text,
                "sql": q.sql,
                "answer": shown(paths[0], q.sql, run(paths[0], q.sql, OPEN)),
            }
            for q in QUESTIONS
        ],
        "runs": runs,
        "requests": [
            {"id": id, "text": text, "sql": {m: asked[m][id] for m in models}}
            for id, text in REQUESTS
        ],
    }


def score(data: dict) -> dict:
    """How many of the questions ended in each verdict, per model and prompt."""
    return {
        model: {prompt: Counter(r["verdict"] for r in runs.values()) for prompt, runs in by.items()}
        for model, by in data["runs"].items()
    }


def missing_lines(paths: list[Path]) -> list[dict]:
    """The notes with one line taken out: which questions go wrong then."""
    reference = {q.id: q.sql for q in QUESTIONS}
    dropped = [{"line": line, "not_right": []} for line in NOTES.splitlines()]
    for line in recorded():
        if line["prompt"].startswith("without"):
            sql = sql_in(line["tries"][-1]["reply"])
            if verdict(paths, sql, reference[line["id"]]) != "right":
                dropped[int(line["prompt"].split()[1])]["not_right"].append(line["id"])
    return dropped


def risks(folder: Path) -> dict:
    """Every risky query under every combination of the four limits."""
    outcomes = []
    columns = {name: ["name", "email"] if "email" in sql else [] for name, sql in RISKY}
    columns["The whole table"] = ["id", "customer_id", "game_id", "ordered", "price", "status"]
    for (name, sql), (read_only, hide, stop, cap) in product(
        RISKY, product((False, True), repeat=4)
    ):
        path = folder / "risk.db"
        path.unlink(missing_ok=True)
        build(path)
        limits = Limits(
            read_only=read_only,
            hidden=("customers.email",) if hide else (),
            max_steps=Limits.max_steps if stop else None,
            max_rows=Limits.max_rows if cap else None,
        )
        try:
            rows = run(path, sql, limits)
            result = {"columns": columns[name], "rows": rows[:SHOWN], "n": len(rows), "error": None}
        except sqlite3.Error as error:
            result = {"columns": [], "rows": [], "n": 0, "error": str(error)}
        left = run(path, "SELECT count(*) FROM orders")[0][0]
        outcomes.append({"query": name, "on": [read_only, hide, stop, cap], "left": left} | result)
    return {
        "queries": [{"name": name, "sql": sql} for name, sql in RISKY],
        "limits": {"steps": Limits.max_steps, "rows": Limits.max_rows},
        "outcomes": outcomes,
    }


def main() -> None:
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        paths = stores(folder)
        data = answers(paths)
        extra = {"score": score(data), "missing_lines": missing_lines(paths)}
        print("wrote", write_json(LESSON, "answers", data | extra, seed=0, digits=None))
        print("wrote", write_json(LESSON, "risks", risks(folder), seed=0))


if __name__ == "__main__":
    main()
