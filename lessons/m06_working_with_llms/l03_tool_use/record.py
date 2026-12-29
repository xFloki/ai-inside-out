"""Record real tool-use conversations with a small open model. Slow: run it by hand.

    uv run python -m lessons.m06_working_with_llms.l03_tool_use.record

Runs every scenario below on ``Qwen/Qwen3-1.7B`` (CPU, greedy decoding) and writes
``recordings.json`` next to this file. For each call to the model it keeps the exact
prompt the model read and the exact text it wrote, which is what the page shows.
``export.py`` turns the committed recording into the page's data, so nobody needs to
download a model to rebuild the site. Takes about a minute on 4 CPU cores.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from lessons.common.llm import Completion, LocalLLM, Message
from lessons.common.seeds import seed_everything
from lessons.m06_working_with_llms.l03_tool_use.tool_use import (
    DEMO_TOOLS,
    SYSTEM_PROMPT,
    run_tool_loop,
)

MODEL = "Qwen/Qwen3-1.7B"
RECORDINGS = Path(__file__).with_name("recordings.json")

#: id and question of every recorded conversation.
SCENARIOS = [
    ("single_call", "What is the weather in Tokyo?"),
    ("optional_argument", "What's the temperature in Sydney in Fahrenheit?"),
    ("two_calls", "What is the weather in Paris, and what is 7 * 9 / 5 + 32?"),
    ("tool_error", "What is the weather in Atlantis?"),
    ("no_tool", "What is the capital of France?"),
    ("missed_call", "How many degrees warmer is Cairo than Oslo right now?"),
    (
        "clearer_question",
        "Look up the weather in Cairo and in Oslo, then tell me how many degrees warmer Cairo is.",
    ),
]


def record_scenario(llm: LocalLLM, question: str) -> dict:
    calls: list[dict] = []
    started = [time.perf_counter()]

    def keep(completion: Completion) -> None:
        now = time.perf_counter()
        calls.append(
            {
                "prompt": llm.last_prompt,
                "output": llm.last_output,
                "stop_reason": completion.stop_reason,
                "input_tokens": completion.usage.input_tokens,
                "output_tokens": completion.usage.output_tokens,
                "seconds": round(now - started[0], 1),
            }
        )
        started[0] = now

    start = [Message.system(SYSTEM_PROMPT), Message.user(question)]
    conversation = run_tool_loop(llm, start, DEMO_TOOLS, on_completion=keep)
    return {"messages": [message.to_dict() for message in conversation], "calls": calls}


def main() -> None:
    seed_everything(0)
    scenarios = []
    llm = LocalLLM(MODEL)
    for scenario_id, question in SCENARIOS:
        print(f"recording {scenario_id} …", flush=True)
        scenarios.append({"id": scenario_id, **record_scenario(llm, question)})
    recording = {
        "model": MODEL,
        "hardware": "4 CPU cores, no GPU",
        "decoding": "greedy (temperature 0)",
        "scenarios": scenarios,
    }
    RECORDINGS.write_text(json.dumps(recording, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {RECORDINGS}")


if __name__ == "__main__":
    main()
