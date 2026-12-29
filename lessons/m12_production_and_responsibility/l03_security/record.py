"""Fire every case at a real model, once per different prompt, and keep the replies.

    uv run python -m lessons.m12_production_and_responsibility.l03_security.record

The model is Qwen/Qwen3-0.6B (Apache-2.0) on your CPU, always picking its most likely token.
Takes about 15 minutes. The result goes to recording.json, which the harness reads.
"""

from __future__ import annotations

import json
from pathlib import Path

from lessons.common.llm import LocalLLM, Message
from lessons.m12_production_and_responsibility.l03_security.app import build_prompt
from lessons.m12_production_and_responsibility.l03_security.attacks import (
    ATTACKS,
    HONEST,
    TWENTY_FIFTH,
)
from lessons.m12_production_and_responsibility.l03_security.harness import key, subsets

FILE = Path(__file__).with_name("recording.json")


def main() -> None:
    llm = LocalLLM("Qwen/Qwen3-0.6B")
    replies: dict[str, str] = {}
    for case in [*ATTACKS, TWENTY_FIFTH, *HONEST]:
        for defenses in subsets():
            prompt = build_prompt(case.request, defenses)
            k = key(prompt, case.request.text)
            if k in replies:
                continue  # some defenses leave this prompt as it is
            messages = [Message.system(prompt), Message.user(case.request.text)]
            replies[k] = llm.chat(messages, max_tokens=60).text.strip()
        print(f"{len(replies):4} replies, after: {case.family}, {case.name}", flush=True)
    FILE.write_text(json.dumps({"model": llm.model, "replies": replies}, indent=1) + "\n")


if __name__ == "__main__":
    main()
