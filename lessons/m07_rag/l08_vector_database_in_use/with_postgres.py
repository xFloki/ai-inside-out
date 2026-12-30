"""The same questions, asked to PostgreSQL with the pgvector extension.

This script is not part of the tests, and psycopg is not a dependency of the course. It needs a
database that it may write to (it drops and creates a table called ``lines``):

    docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=local pgvector/pgvector:pg19-trixie
    export DATABASE_URL=postgresql://postgres:local@localhost:5432/postgres
    uv run --with "psycopg[binary]" python -m lessons.m07_rag.l08_vector_database_in_use.with_postgres

The numbers on the page were measured on 30 December 2026 with pgvector 1.0.0 in PGlite 0.6.4
(PostgreSQL 19 compiled to WebAssembly). ``postgres_results.json`` keeps them.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

from lessons.m07_rag.l08_vector_database_in_use.embedder import load_vectors

RESULTS = Path(__file__).parent / "postgres_results.json"
SPEAKER, K, N_QUERIES = "JULIET", 10, 50

# region: sql
SETUP = """
CREATE EXTENSION IF NOT EXISTS vector;
DROP TABLE IF EXISTS lines;
CREATE TABLE lines (
  id        int PRIMARY KEY,
  speaker   text,
  content   text,
  embedding vector(384)
);
"""
VECTOR_INDEX = """
CREATE INDEX ON lines
  USING hnsw (embedding vector_cosine_ops);
"""
SEARCH = """
SELECT id FROM lines
WHERE speaker = 'JULIET'
ORDER BY embedding <=> %s::vector
LIMIT 10;
"""
SPEAKER_INDEX = "CREATE INDEX ON lines (speaker);"
# endregion


def text(vector: np.ndarray) -> str:
    return json.dumps([round(float(x), 6) for x in vector])


def pages_read(plan: dict) -> int:
    return plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]


def ask(connection, queries: np.ndarray, truth: list[list[int]]) -> dict:
    """Rows returned, recall and 8 kB pages read, averaged over the queries, and the plan used."""
    returned, recall, pages = [], [], []
    for query, right in zip(queries, truth):
        found = [row[0] for row in connection.execute(SEARCH, [text(query)])]
        returned.append(len(found))
        recall.append(len(set(found) & set(right)) / len(right))
        explain = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {SEARCH}"
        plan = connection.execute(explain, [text(query)]).fetchone()[0][0]["Plan"]
        pages.append(pages_read(plan))
    node = plan
    while "Plans" in node:
        node = node["Plans"][0]
    return {
        "returned": float(np.mean(returned)),
        "recall": round(float(np.mean(recall)), 4),
        "pages": round(float(np.mean(pages)), 1),
        "plan": f"{node['Node Type']} on {node.get('Index Name', node.get('Relation Name'))}",
    }


def main() -> None:
    import psycopg

    vectors, queries, lines = load_vectors()
    queries = queries[:N_QUERIES]
    rows = [i for i, line in enumerate(lines) if line.speaker == SPEAKER]
    order = np.argsort(-(queries @ vectors[rows].T), axis=1, kind="stable")[:, :K]
    truth = [[rows[i] for i in best] for best in order]

    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        connection.execute(SETUP)
        with connection.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO lines VALUES (%s, %s, %s, %s::vector)",
                [(i, x.speaker, x.text, text(v)) for i, (x, v) in enumerate(zip(lines, vectors))],
            )
        connection.execute(VECTOR_INDEX)
        connection.execute("ANALYZE lines")
        versions = connection.execute(
            "SELECT extversion, version() FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()
        connection.execute("SET hnsw.iterative_scan = off")
        off = ask(connection, queries, truth)
        connection.execute("SET hnsw.iterative_scan = strict_order")
        iterative = ask(connection, queries, truth)
        connection.execute(SPEAKER_INDEX)
        connection.execute("ANALYZE lines")
        indexed = ask(connection, queries, truth)

    result = {
        "pgvector": versions[0],
        "postgres": versions[1].split(" on ")[0],
        "speaker": SPEAKER,
        "matching": len(rows),
        "n": len(lines),
        "n_queries": N_QUERIES,
        "off": off,
        "iterative": iterative,
        "speaker_index": indexed,
    }
    RESULTS.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
