"""Replace the handwritten replies with real ones from Claude. This costs money.

    AIO_ANTHROPIC_KEY=... uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.record --spend

Afterwards, ``export`` puts the new replies on the page. Without ``--spend`` it only prints the highest possible cost. It sends 12 requests: six
questions with two versions of the prompt. The first version already has the two repairs that
the API demands, or nothing would come back. The key is read from the environment and is
never written anywhere.
"""

from __future__ import annotations

import datetime
import json
import os
import sys

from lessons.m06_working_with_llms.l05_prompting_claude.checks import RECORDED
from lessons.m06_working_with_llms.l05_prompting_claude.lint import REJECTED
from lessons.m06_working_with_llms.l05_prompting_claude.replies import CASES
from lessons.m06_working_with_llms.l05_prompting_claude.request import FIXES, MODEL, build_request
from lessons.m06_working_with_llms.l05_prompting_claude.with_libraries import send

VERSIONS = {"before": REJECTED, "after": FIXES}
#: Dollars per million tokens for claude-opus-5-6, checked on 2026-12-29.
INPUT_PRICE, OUTPUT_PRICE = 4.0, 20.0


def highest_cost() -> float:
    """Every reply as long as ``max_tokens`` allows, and a generous 2 characters per token."""
    total = 0.0
    for fixes in VERSIONS.values():
        for case in CASES:
            request = build_request(case.question, fixes)
            characters = len(request["system"]) + len(request["messages"][0]["content"])
            total += characters / 2 * INPUT_PRICE + request["max_tokens"] * OUTPUT_PRICE
    return total / 1_000_000


def main() -> None:
    print(f"12 requests to {MODEL}, ${highest_cost():.2f} at most.")
    if "--spend" not in sys.argv:
        print("Add --spend to send them.")
        return
    import anthropic

    client = anthropic.Anthropic(api_key=os.environ["AIO_ANTHROPIC_KEY"])
    result: dict = {"source": "claude", "model": MODEL, "date": str(datetime.date.today())}
    for version, fixes in VERSIONS.items():
        result[version] = {}
        for case in CASES:
            reply = send(client, build_request(case.question, fixes))
            result[version][case.id] = reply or ""
            print(f"{version:<7} {case.id:<13} {(reply or 'NO REPLY')[:70]!r}")
    RECORDED.parent.mkdir(exist_ok=True)
    RECORDED.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {RECORDED}")


if __name__ == "__main__":
    main()
