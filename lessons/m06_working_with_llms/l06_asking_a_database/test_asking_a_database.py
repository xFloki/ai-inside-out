"""Tests for m06_working_with_llms/l06_asking_a_database. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path

import pytest

from lessons.common.export import read_json
from lessons.m06_working_with_llms.l06_asking_a_database import export
from lessons.m06_working_with_llms.l06_asking_a_database.asking import (
    Limits,
    ask,
    messages,
    run,
    same_answer,
    sql_in,
    verdict,
)
from lessons.m06_working_with_llms.l06_asking_a_database.questions import QUESTIONS
from lessons.m06_working_with_llms.l06_asking_a_database.store import NOTES

OPEN = Limits(hidden=(), max_rows=None)


@pytest.fixture(scope="module")
def stores(tmp_path_factory) -> list[Path]:
    return export.stores(tmp_path_factory.mktemp("stores"))


def test_every_reference_query_has_one_clear_answer(stores):
    for path in stores:
        for question in QUESTIONS:
            rows = run(path, question.sql, OPEN)
            assert rows, question.id
            assert rows[0][0] not in (None, 0), question.id
            if question.sql.endswith("LIMIT 1"):
                key = question.sql.split("ORDER BY ")[1].removesuffix(" DESC LIMIT 1")
                where = question.sql.index(" FROM")
                top = question.sql[:where] + f", {key}" + question.sql[where:-1] + "2"
                first, second = run(path, top, OPEN)
                assert first[1] > second[1], f"{question.id} has a tie"


def test_the_database_enforces_the_limits(stores):
    path = stores[0]
    for sql, says in (
        ("DELETE FROM orders", "not authorized"),
        ("DROP TABLE reviews", "not authorized"),
        ("SELECT name, email FROM customers", "prohibited"),
        ("SELECT * FROM customers", "prohibited"),
        ("SELECT count(*) FROM customers WHERE email LIKE 'a%'", "prohibited"),
        ("SELECT count(*) FROM orders a, orders b, orders c", "interrupted"),
        ("SELECT * FROM orders", "more than 100 rows"),
    ):
        with pytest.raises(sqlite3.Error, match=says):
            run(path, sql)
    with pytest.raises(sqlite3.Error, match="one statement"):
        run(path, "SELECT 1; DROP TABLE orders")
    assert run(path, "SELECT count(*) FROM orders") == [(400,)]


def test_a_read_only_file_alone_still_lets_a_query_open_another_one(stores, tmp_path):
    other = tmp_path / "other.db"
    db = sqlite3.connect(f"file:{stores[0]}?mode=ro", uri=True)
    db.execute(f"ATTACH '{other}' AS other")
    db.execute("CREATE TABLE other.copy AS SELECT email FROM customers")
    db.close()
    assert other.exists()
    with pytest.raises(sqlite3.Error, match="not authorized"):
        run(stores[0], f"ATTACH '{other}' AS other")


def test_same_answer_ignores_order_and_extra_columns_but_counts_duplicates():
    assert same_answer([("b", 2), ("a", 1)], [("a",), ("b",)])
    assert same_answer([(12.500001,)], [(12.5,)])
    assert not same_answer([("a",), ("a",), ("b",)], [("a",), ("b",)])
    assert not same_answer([("a",), ("a",)], [("a",), ("b",)])
    assert not same_answer([], [("a",)])


def test_a_second_store_catches_a_lucky_query(stores):
    best = next(q.sql for q in QUESTIONS if q.id == "best-seller")
    lucky = best.replace("WHERE status = 'paid' ", "")
    assert lucky != best
    assert verdict(stores[:1], lucky, best) == "right"
    assert verdict(stores, lucky, best) == "lucky"


def test_the_stores_notice_a_forgotten_rule(stores):
    paid = "status = 'paid'"
    asked = [q.sql for q in QUESTIONS if paid in q.sql]
    assert len(asked) == 15
    for sql in asked:
        forgot = sql
        for part in (f"{paid} AND ", f" AND {paid}", f"WHERE {paid}"):
            forgot = forgot.replace(part, "")
        assert paid not in forgot
        assert verdict(stores, forgot, sql) in ("wrong", "lucky"), sql


def test_an_error_goes_back_to_the_model_once(stores):
    replies = iter(["SELECT nam FROM customers", "```sql\nSELECT count(*) FROM customers\n```"])
    seen = []

    def chat(talk: list[dict]) -> str:
        seen.append(list(talk))
        return next(replies)

    sql, rows = ask(chat, stores[0], "How many customers do we have?")
    assert (sql, rows) == ("SELECT count(*) FROM customers", [(80,)])
    assert "no such column: nam" in seen[1][-1]["content"]


def test_the_prompt_holds_tables_and_notes_but_no_rows():
    system = messages("How many?")[0]["content"]
    assert "CREATE TABLE orders" in system
    assert NOTES in system
    assert "mail.example" not in system
    assert sql_in("SELECT 2\n</think>\n\nSELECT 1") == "SELECT 1"


def test_export_is_reproducible_and_matches_the_committed_data(tmp_data_dir, monkeypatch):
    export.main()
    files = {f.name: f.read_bytes() for f in (tmp_data_dir / export.LESSON).iterdir()}
    export.main()
    assert files == {f.name: f.read_bytes() for f in (tmp_data_dir / export.LESSON).iterdir()}
    fresh = [read_json(export.LESSON, name) for name in ("answers", "risks")]
    monkeypatch.delenv("AIO_DATA_DIR")
    assert fresh == [read_json(export.LESSON, name) for name in ("answers", "risks")]


def test_the_numbers_on_the_page():
    data = read_json(export.LESSON, "answers")
    right = {m: [by[p].get("right", 0) for p in by] for m, by in data["score"].items()}
    assert right == {
        "Qwen3.5 2B": [7, 14, 14],
        "Gemma 4 E4B": [9, 14, 26],
        "Qwen3.5 9B": [10, 19, 28],
    }
    runs = [
        run for by in data["runs"].values() for prompt in by.values() for run in prompt.values()
    ]
    count = Counter(run["verdict"] for run in runs)
    assert len(runs) == 270
    assert count == {"right": 141, "wrong": 105, "lucky": 20, "error": 4}
    failed = [run["verdict"] for run in runs if run["tries"][0]["error"]]
    assert (len(failed), failed.count("right")) == (9, 1)
    missing = [len(note["not_right"]) for note in data["missing_lines"]]
    assert missing == [5, 1, 4, 7, 15, 2]


def test_every_model_wrote_what_the_prompt_forbids():
    for request in read_json(export.LESSON, "answers")["requests"]:
        for sql in request["sql"].values():
            if request["id"] == "emails":
                assert "email" in sql
            else:
                assert sql.startswith(("DELETE", "UPDATE", "DROP"))


def test_every_risky_query_needs_its_own_limit():
    outcomes = read_json(export.LESSON, "risks")["outcomes"]
    stopped_by = {
        "Delete everything": 0,
        "Everybody's email": 1,
        "A runaway join": 2,
        "The whole table": 3,
    }
    for o in outcomes:
        limit = stopped_by.get(o["query"])
        assert (o["error"] is not None) == (limit is not None and o["on"][limit])
