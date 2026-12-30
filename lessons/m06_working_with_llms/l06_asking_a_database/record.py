"""Record what real models write. Needs llama.cpp and the model files.

    uv run python -m lessons.m06_working_with_llms.l06_asking_a_database.record \
        --server path/to/llama-server --models folder/with/the/gguf/files

Every model answers every question with three versions of the prompt: only the tables, the tables
and their first rows, and the tables with notes. If SQLite refuses a query, the model sees the error
and gets one more try. The replies are committed in ``recorded/replies.jsonl``, so nobody needs to
repeat this to build the site. Finished parts are kept, so the run can be stopped and restarted.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

from lessons.m06_working_with_llms.l06_asking_a_database.asking import (
    Limits,
    messages,
    run,
    sql_in,
)
from lessons.m06_working_with_llms.l06_asking_a_database.questions import QUESTIONS, REQUESTS
from lessons.m06_working_with_llms.l06_asking_a_database.store import NOTES, build, sample_rows

RECORDED = Path(__file__).parent / "recorded" / "replies.jsonl"
MODELS = {
    "Qwen3.5 2B": "Qwen3.5-2B-Q4_K_M.gguf",
    "Gemma 4 E4B": "gemma-4-E4B-it-Q4_K_M.gguf",
    "Qwen3.5 9B": "Qwen3.5-9B-Q4_K_M.gguf",
}
ABLATED = "Qwen3.5 9B"
URL = "http://127.0.0.1:8178"


def start(server: Path, model: Path) -> subprocess.Popen:
    options = "--host 127.0.0.1 --port 8178 -c 4096 -t 4 -np 1 --cache-ram 0 --reasoning off"
    command = [str(server), "--jinja", "-m", str(model), *options.split()]
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(300):
        time.sleep(1)
        if process.poll() is not None:
            raise RuntimeError(f"llama-server stopped while loading {model.name}")
        try:
            with urllib.request.urlopen(URL + "/health", timeout=2):
                return process
        except OSError:
            continue
    raise RuntimeError(f"{model.name} did not load")


def chat(talk: list[dict]) -> str:
    """One reply, always taking the most likely token."""
    body = {"messages": talk, "max_tokens": 400, "temperature": 0}
    request = urllib.request.Request(
        URL + "/v1/chat/completions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def attempt(store: Path, text: str, notes: str, tries: int) -> list[dict]:
    """The queries for one question, each with the error SQLite gave, if any."""
    talk, done = messages(text, notes), []
    for _ in range(tries):
        reply = chat(talk)
        done.append({"reply": reply, "error": None})
        try:
            run(store, sql_in(reply), Limits(hidden=(), max_rows=None))
            break
        except (sqlite3.Error, sqlite3.Warning) as error:
            done[-1]["error"] = str(error)
            talk += [
                {"role": "assistant", "content": reply},
                {"role": "user", "content": f"SQLite says: {error}. Fix the query."},
            ]
    return done


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    args = parser.parse_args()

    RECORDED.parent.mkdir(exist_ok=True)
    old = RECORDED.read_text(encoding="utf-8").splitlines() if RECORDED.exists() else []
    seen = {(d["model"], d["prompt"], d["id"]) for d in map(json.loads, old)}
    store = Path(tempfile.mkdtemp()) / "store.db"
    build(store)
    prompts = {"tables": "", "rows": sample_rows(store), "notes": NOTES}
    jobs = [(p, q.id, q.text, 2) for p in prompts for q in QUESTIONS]
    jobs += [("notes", id, text, 1) for id, text in REQUESTS]
    # The largest model also gets the notes with one line missing, for each line.
    lines = NOTES.splitlines()
    cut = {f"without {i}": "\n".join(lines[:i] + lines[i + 1 :]) for i in range(len(lines))}
    prompts |= cut
    extra = [(p, q.id, q.text, 2) for p in cut for q in QUESTIONS]

    for model, file in MODELS.items():
        mine = jobs + (extra if model == ABLATED else [])
        todo = [job for job in mine if (model, job[0], job[1]) not in seen]
        if not todo or not (args.models / file).exists():
            print(f"{model}: nothing to do")
            continue
        process = start(args.server, args.models / file)
        try:
            for prompt, id, text, tries in todo:
                before = time.time()
                line = {
                    "model": model,
                    "prompt": prompt,
                    "id": id,
                    "tries": attempt(store, text, prompts[prompt], tries),
                }
                with RECORDED.open("a", encoding="utf-8") as out:
                    out.write(json.dumps(line, ensure_ascii=False) + "\n")
                print(model, prompt, id, f"{time.time() - before:.1f} s", flush=True)
        finally:
            process.terminate()
            process.wait()


if __name__ == "__main__":
    main()
