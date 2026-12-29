"""Record real agent runs with a small open model. Slow: run it by hand.

    uv run python -m lessons.m08_agents.l01_agent_loop.record

Runs every task below on ``Qwen/Qwen3-1.7B`` (CPU, greedy decoding) and writes
``recordings.json`` next to this file. ``export.py`` turns the committed recording into
the page's data, so nobody needs to download a model to rebuild the site. Takes about
four minutes on 4 CPU cores.

Nothing is cherry-picked: every task in the list is recorded and shown, including the
ones the model gets wrong.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

from lessons.common.llm import LocalLLM, Message
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l01_agent_loop.agent_loop import SHOP_TOOLS, run_agent, system_prompt

MODEL = "Qwen/Qwen3-1.7B"
RECORDINGS = Path(__file__).with_name("recordings.json")

#: id, the task, and the answer a careful person would give after reading the files.
TASKS = [
    ("bells", "How many bells were sold in March and April together?", "15"),
    ("helmet_price", "What does a helmet cost?", "45 euros"),
    ("march_revenue", "How much money did the shop take in March?", "200 euros"),
    ("may_helmets", "What will 2 helmets cost in May?", "98 euros"),
    ("phone", "What is Mara's phone number?", "It is not in the files."),
]


def main() -> None:
    seed_everything(0)
    llm = LocalLLM(MODEL)
    runs = []
    for task_id, task, expected in TASKS:
        print(f"recording {task_id} …", flush=True)
        started = time.perf_counter()
        run = run_agent(llm, task, SHOP_TOOLS)
        seconds = round(time.perf_counter() - started, 1)
        runs.append({"id": task_id, "expected": expected, "seconds": seconds, **asdict(run)})
        print(f"  {run.outcome}: {run.answer!r} ({seconds} s)", flush=True)
    # The same first call as the phone run, without the stop sequence: what the loop prevents.
    task = TASKS[-1][1]
    messages = [Message.system(system_prompt(SHOP_TOOLS)), Message.user(f"Task: {task}")]
    unstopped = llm.chat(messages, max_tokens=300).text.strip()
    print(f"without the stop sequence:\n{unstopped}", flush=True)
    recording = {
        "model": MODEL,
        "hardware": "4 CPU cores, no GPU",
        "decoding": "greedy (temperature 0)",
        "runs": runs,
        "without_stop": {"task": task, "raw": unstopped},
    }
    RECORDINGS.write_text(json.dumps(recording, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {RECORDINGS}")


if __name__ == "__main__":
    main()
