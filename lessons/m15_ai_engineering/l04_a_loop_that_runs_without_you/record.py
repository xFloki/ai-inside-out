"""Record what a real model answers in every version of the loop. Needs llama.cpp and a model file.

    uv run python -m lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.record \
        --server path/to/llama-server --model path/to/gemma-4-E4B-it-Q4_K_M.gguf

It runs the night with every set of checks and saves each reply under a fingerprint of the
conversation that led to it, in ``recorded/replies.json``. The model always picks its most likely
token, so the same conversation gives the same reply and is asked only once. ``export.py`` and the
tests play the loop again from this file. A run can be stopped and restarted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
import urllib.request
from pathlib import Path

from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.loop import run_night
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.night import NIGHT

RECORDED = Path(__file__).parent / "recorded" / "replies.json"
MODEL = "Gemma 4 E4B"
CHECK_SETS = (
    ["fields"],
    ["fields", "others"],
    ["fields", "yesterday"],
    ["fields", "yesterday-strict"],
    ["fields", "others", "yesterday"],
    ["fields", "others", "yesterday-strict"],
)
URL = "http://127.0.0.1:8178"


def key(messages: list[dict]) -> str:
    return hashlib.sha256(json.dumps(messages).encode()).hexdigest()[:16]


def load() -> dict:
    return json.loads(RECORDED.read_text(encoding="utf-8")) if RECORDED.exists() else {}


def replay(messages: list[dict]) -> str:
    """The recorded reply to this conversation. Fails if the prompt or a page has changed."""
    replies = load() if not hasattr(replay, "replies") else replay.replies
    replay.replies = replies
    if key(messages) not in replies:
        raise KeyError("no recorded reply to this conversation: run record.py again")
    return replies[key(messages)]["reply"]


def ask_server(messages: list[dict]) -> dict:
    body = {"messages": messages, "temperature": 0, "max_tokens": 200, "cache_prompt": False}
    request = urllib.request.Request(
        URL + "/v1/chat/completions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=600) as response:
        answer = json.load(response)
    return {
        "reply": answer["choices"][0]["message"]["content"],
        "tokens_in": answer["usage"]["prompt_tokens"],
        "tokens_out": answer["usage"]["completion_tokens"],
        "seconds": round(time.perf_counter() - start, 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", required=True)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    replies = load()

    def ask(messages: list[dict]) -> str:
        k = key(messages)
        if k not in replies:
            replies[k] = ask_server(messages)
            RECORDED.parent.mkdir(exist_ok=True)
            RECORDED.write_text(
                json.dumps(replies, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
            )
        return replies[k]["reply"]

    command = [args.server, "-m", args.model, "--host", "127.0.0.1", "--port", "8178"]
    command += ["-c", "4096", "-np", "1", "-t", "4", "--cache-ram", "0", "--jinja"]
    command += ["--reasoning", "off"]
    server = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(300):
            time.sleep(1)
            try:
                urllib.request.urlopen(URL + "/health", timeout=2)
                break
            except OSError:
                continue
        for checks in CHECK_SETS:
            run_night(NIGHT, ask, checks, breaker=None)
            print(checks, len(replies), "replies so far")
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
