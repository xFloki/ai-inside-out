"""Ask the store a question, or see how three recorded models did.

    uv run python -m lessons.m06_working_with_llms.l06_asking_a_database.demo
    uv run python -m lessons.m06_working_with_llms.l06_asking_a_database.demo "Your question?"

The first form needs no model. The second downloads a small one and runs it on your machine.
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
from pathlib import Path

from lessons.common.llm import Message, get_llm
from lessons.m06_working_with_llms.l06_asking_a_database.asking import ask
from lessons.m06_working_with_llms.l06_asking_a_database.export import answers, score, stores


def main() -> None:
    with tempfile.TemporaryDirectory() as name:
        paths = stores(Path(name))
        if len(sys.argv) > 1:
            llm = get_llm("local")
            try:
                sql, rows = ask(
                    lambda talk: llm.chat([Message.from_dict(m) for m in talk]).text,
                    paths[0],
                    sys.argv[1],
                )
            except sqlite3.Error as error:
                print(f"SQLite refused the query: {error}")
                return
            print(f"{sql}\n\n{rows}")
            return
        data = answers(paths)
    print("right answers out of 30, and wrong ones that raised no error\n")
    print(f"{'':12}{'tables only':>14}{'plus rows':>14}{'plus notes':>14}")
    for model, by in score(data).items():
        cells = [f"{c['right']} / {c['wrong'] + c['lucky']}" for c in by.values()]
        print(f"{model:12}" + "".join(f"{cell:>14}" for cell in cells))
    for prompt in ("tables", "notes"):
        run = data["runs"]["Qwen3.5 9B"][prompt]["spain"]
        print(f"\nHow many customers live in Spain? ({prompt})\n  {run['tries'][-1]['sql']}")
        print(f"  {run['answer']['rows'][0][0]}, {run['verdict']}")


if __name__ == "__main__":
    main()
