"""Record which tool a real model picks. Needs llama.cpp and a model file.

    uv run python -m lessons.m08_agents.l10_many_tools_and_remote_servers.record \
        --server path/to/llama-server --model path/to/gemma-4-E4B-it-Q4_K_M.gguf

Every reply is saved under a fingerprint of the messages and the tools that led to it, in
``recorded/replies.json``. The model always takes its most likely token. A run can be stopped and
restarted, and ``evaluate.py`` and the tests need only the file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
import urllib.request
from pathlib import Path

RECORDED = Path(__file__).parent / "recorded" / "replies.json"
MODEL = "Gemma 4 E4B"
URL = "http://127.0.0.1:8179"


def key(messages: list[dict], tools: list[dict]) -> str:
    return hashlib.sha256(json.dumps([messages, tools]).encode()).hexdigest()[:16]


def load() -> dict:
    return json.loads(RECORDED.read_text(encoding="utf-8")) if RECORDED.exists() else {}


def save(replies: dict) -> None:
    RECORDED.parent.mkdir(exist_ok=True)
    text = json.dumps(replies, indent=1, ensure_ascii=False)
    RECORDED.write_text(text + "\n", encoding="utf-8")


def replay(messages: list[dict], tools: list[dict]) -> dict:
    """The recorded reply. Fails if a prompt, a tool or the search has changed."""
    if not hasattr(replay, "replies"):
        replay.replies = load()
    k = key(messages, tools)
    if k not in replay.replies:
        raise KeyError("no recorded reply to this prompt: run record.py again")
    return replay.replies[k]


def ask_server(messages: list[dict], tools: list[dict]) -> dict:
    body = {"messages": messages, "tools": tools, "temperature": 0, "max_tokens": 150}
    request = urllib.request.Request(
        URL + "/v1/chat/completions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=1200) as response:
        answer = json.load(response)
    message = answer["choices"][0]["message"]
    reply = {"tool": None, "args": {}, "tokens": answer["usage"]["prompt_tokens"]}
    if message.get("tool_calls"):
        call = message["tool_calls"][0]["function"]
        reply["tool"] = call["name"]
        try:
            reply["args"] = json.loads(call["arguments"])
        except ValueError:
            reply["args"] = {}
    else:
        reply["text"] = message.get("content") or ""
    return reply


def main() -> None:
    from lessons.m08_agents.l10_many_tools_and_remote_servers.evaluate import SETUPS, run

    parser = argparse.ArgumentParser()
    parser.add_argument("--server", required=True)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    replies, used = load(), set()

    def ask(messages: list[dict], tools: list[dict]) -> dict:
        k = key(messages, tools)
        used.add(k)
        if k not in replies:
            replies[k] = ask_server(messages, tools)
            save(replies)
        return replies[k]

    command = [args.server, "-m", args.model, "--host", "127.0.0.1", "--port", "8179"]
    command += ["-c", "16384", "-np", "1", "-t", "4", "--cache-ram", "0", "--jinja"]
    command += ["--reasoning", "off", "--swa-full"]
    server = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(300):
            time.sleep(1)
            try:
                urllib.request.urlopen(URL + "/health", timeout=2)
                break
            except OSError:
                continue
        for setup in SETUPS:
            start = time.perf_counter()
            results = run(setup, ask)
            right = sum(r["right"] for r in results)
            seconds = time.perf_counter() - start
            print(f"{setup}: {right} of {len(results)}, {seconds:.0f} s", flush=True)
        save({k: reply for k, reply in replies.items() if k in used})
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
