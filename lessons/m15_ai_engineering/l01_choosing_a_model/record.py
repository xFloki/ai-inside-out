"""Record every candidate on every message. Needs llama.cpp and the model files.

    uv run python -m lessons.m15_ai_engineering.l01_choosing_a_model.record \
        --server path/to/llama-server --models folder/with/the/gguf/files

For each model it starts ``llama-server``, sends the 80 messages one at a time with the
same prompt, and saves the answer, the probabilities of the first token, the time and the
memory of the process. The result is committed as ``recorded/runs.jsonl``, so nobody needs
to repeat this to build the site: ``export.py`` only reads it. Finished models are kept,
so the run can be stopped and restarted.

No candidate runs with thinking on: the job is one word, and the question is what a model
costs per message.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import time
import urllib.request
from pathlib import Path

from lessons.m15_ai_engineering.l01_choosing_a_model.candidates import CANDIDATES, RECORDED
from lessons.m15_ai_engineering.l01_choosing_a_model.choosing_a_model import recorded
from lessons.m15_ai_engineering.l01_choosing_a_model.messages import SETS
from lessons.m15_ai_engineering.l01_choosing_a_model.prompt import PROMPTS, build

THREADS = 4
CONTEXT = 1024
MAX_TOKENS = 16
TOP = 10
URL = "http://127.0.0.1:8177"


def post(path: str, body: dict) -> dict:
    request = urllib.request.Request(
        URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


def start(server: Path, model: Path) -> subprocess.Popen:
    options = {
        "-m": model,
        "--host": "127.0.0.1",
        "--port": "8177",
        "-c": CONTEXT,
        "-t": THREADS,
        "-np": 1,
        "--cache-ram": 0,
        "--load-mode": "none",  # read the file into memory, so the process shows what it needs
        "--reasoning": "off",
    }
    command = [str(server), "--jinja"]
    for name, value in options.items():
        command += [name, str(value)]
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


def peak_memory_mb(process: subprocess.Popen, model: Path) -> int:
    """The most memory the process has used so far, as Linux reports it.

    Windows and macOS have no ``/proc``, so there it returns the size of the model file. That is
    a low estimate: in the recorded run the process needed 0.1 to 0.9 GB more than the file.
    """
    status = Path(f"/proc/{process.pid}/status")
    if not status.exists():
        return round(model.stat().st_size / 1e6)
    line = next(line for line in status.read_text().splitlines() if line.startswith("VmHWM"))
    return round(int(line.split()[1]) * 1024 / 1e6)


# region: ask
def ask(prompt: str, text: str) -> dict:
    """One message, always taking the most likely token."""
    reply = post(
        "/v1/chat/completions",
        {
            "messages": build(prompt, text),
            "max_tokens": MAX_TOKENS,
            "temperature": 0,
            "logprobs": True,
            "top_logprobs": TOP,
            "cache_prompt": False,  # read all of it every time
        },
    )
    choice, timings = reply["choices"][0], reply["timings"]
    first = choice["logprobs"]["content"][0]["top_logprobs"]
    chances = [(t["token"], math.exp(t["logprob"])) for t in first]
    return {
        "output": choice["message"]["content"],
        "first": [(token, round(p, 8)) for token, p in chances],
        "ms": round(timings["prompt_ms"] + timings["predicted_ms"]),
        "prompt_tokens": timings["prompt_n"],
        "tokens": timings["predicted_n"],
    }


# endregion


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    args = parser.parse_args()

    RECORDED.parent.mkdir(exist_ok=True)
    done = recorded() if RECORDED.exists() else {}
    for candidate in CANDIDATES:
        path = args.models / candidate.file
        if candidate.id in done:
            print(f"{candidate.id}: already recorded, skipped")
            continue
        if not path.exists():
            print(f"{candidate.id}: {candidate.file} is not in the folder, skipped")
            continue
        process = start(args.server, path)
        try:
            ask("definitions", "Warm up.")
            runs = {
                prompt: {
                    name: [ask(prompt, message.text) for message in messages]
                    for name, messages in SETS.items()
                }
                for prompt in PROMPTS
            }
            memory = peak_memory_mb(process, path)
        finally:
            process.terminate()
            process.wait()
        line = {
            "model": candidate.id,
            "file_mb": round(path.stat().st_size / 1e6),
            "memory_mb": memory,
            "runs": runs,
        }
        with RECORDED.open("a", encoding="utf-8") as file:
            file.write(json.dumps(line, ensure_ascii=False) + "\n")
        print(candidate.id, memory, "MB", flush=True)


if __name__ == "__main__":
    main()
