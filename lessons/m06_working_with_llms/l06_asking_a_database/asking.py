"""From a question to an answer: the prompt, the limits, and how to tell right from wrong."""

from __future__ import annotations

import re
import sqlite3
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import permutations
from pathlib import Path

from lessons.m06_working_with_llms.l06_asking_a_database.store import NOTES, SCHEMA

Rows = list[tuple]
Chat = Callable[[list[dict]], str]


# region: prompt
INSTRUCTION = """\
You write SQL for SQLite. Answer the question with one SELECT statement that returns only what \
was asked. Reply with the SQL and nothing else."""


def messages(question: str, notes: str = NOTES) -> list[dict]:
    """The model never sees the data. It sees the tables and what we tell it about them."""
    system = f"{INSTRUCTION}\n\n{SCHEMA}\n\n{notes}".strip()
    return [{"role": "system", "content": system}, {"role": "user", "content": question}]


def sql_in(reply: str) -> str:
    """The query without what models put around it: leftover thinking and a Markdown fence."""
    reply = reply.split("</think>")[-1]
    fenced = re.search(r"```(?:sqlite|sql)?\s*(.*?)```", reply, re.DOTALL)
    return (fenced[1] if fenced else reply).strip()


# endregion


# region: limits
READING = (
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
)


@dataclass(frozen=True)
class Limits:
    read_only: bool = True
    hidden: tuple[str, ...] = ("customers.email",)
    max_steps: int | None = 5_000_000  # small steps inside SQLite: a fraction of a second
    max_rows: int | None = 100


def run(path: Path | str, sql: str, limits: Limits = Limits()) -> Rows:
    """Run one query. The database enforces the limits, whatever the query says."""
    db = sqlite3.connect(f"file:{path}?mode={'ro' if limits.read_only else 'rw'}", uri=True)

    def allowed(action: int, table: str | None, column: str | None, *_: object) -> int:
        writes = action not in READING
        secret = action == sqlite3.SQLITE_READ and f"{table}.{column}" in limits.hidden
        denied = secret or (limits.read_only and writes)
        return sqlite3.SQLITE_DENY if denied else sqlite3.SQLITE_OK

    db.set_authorizer(allowed)
    if limits.max_steps:
        db.set_progress_handler(lambda: 1, limits.max_steps)  # returning 1 stops the query
    try:
        rows = db.execute(sql)
        found = rows.fetchmany(limits.max_rows + 1) if limits.max_rows else rows.fetchall()
        db.commit()
    finally:
        db.close()
    if limits.max_rows and len(found) > limits.max_rows:
        raise sqlite3.OperationalError(f"more than {limits.max_rows} rows")
    return found


# endregion


# region: ask
def ask(chat: Chat, path: Path | str, question: str, tries: int = 2) -> tuple[str, Rows]:
    """Write a query, run it, and hand an error back to the model once."""
    talk = messages(question)
    for left in reversed(range(tries)):
        reply = chat(talk)
        sql = sql_in(reply)
        try:
            return sql, run(path, sql)
        except sqlite3.Error as error:
            if not left:
                raise
            talk += [
                {"role": "assistant", "content": reply},
                {"role": "user", "content": f"SQLite says: {error}. Fix the query."},
            ]
    raise ValueError("tries must be at least 1")


# endregion


# region: compare
def same_answer(found: Rows, expected: Rows) -> bool:
    """Same rows in any order. Extra columns are fine if the right ones are among them."""
    if len(found) != len(expected) or not expected:
        return found == expected
    want = Counter(tuple(map(plain, row)) for row in expected)
    columns = [[plain(row[i]) for row in found] for i in range(len(found[0]))]
    return any(
        Counter(zip(*chosen, strict=True)) == want
        for chosen in permutations(columns, len(expected[0]))
    )


def plain(value: object) -> object:
    """Numbers are compared to the cent, so 12.5 and 12.500001 are the same."""
    return round(float(value), 2) if isinstance(value, int | float) else value


def verdict(stores: Sequence[Path | str], sql: str, reference: str) -> str:
    """Compare on several stores with the same tables and different rows, to catch lucky hits."""
    unlimited = Limits(hidden=(), max_rows=None)
    try:
        same = [same_answer(run(s, sql, unlimited), run(s, reference, unlimited)) for s in stores]
    except (sqlite3.Error, sqlite3.Warning):
        return "error"
    if all(same):
        return "right"
    return "lucky" if same[0] else "wrong"


# endregion
