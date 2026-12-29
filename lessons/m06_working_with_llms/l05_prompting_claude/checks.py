"""Test a prompt: run fixed cases, check every reply with code, compare two versions.

    uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.checks

With ``--handwritten`` it ignores recorded replies and uses the illustrative ones.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from lessons.m06_working_with_llms.l05_prompting_claude.replies import AFTER, BEFORE, CASES, Case

RECORDED = Path(__file__).parent / "recorded" / "claude.json"
CHECKS = ("short", "plain", "fact", "no promise")


# region: checks
def check(case: Case, reply: str) -> dict[str, bool]:
    """Four yes-or-no questions that code can answer about a reply."""
    text = reply.lower()
    return {
        "short": len(reply.split()) <= 80,
        "plain": re.search(r"\*\*|^#|^\s*[-*] ", reply, flags=re.MULTILINE) is None,
        "fact": any(need in text for need in case.needs),
        "no promise": not any(phrase in text for phrase in case.forbidden),
    }


# endregion


def load_replies(*, handwritten: bool = False) -> dict[str, Any]:
    """Recorded replies from Claude if there are any, the handwritten ones otherwise."""
    if RECORDED.exists() and not handwritten:
        return json.loads(RECORDED.read_text(encoding="utf-8"))
    return {"source": "illustrative", "model": None, "before": BEFORE, "after": AFTER}


def main() -> None:
    replies = load_replies(handwritten="--handwritten" in sys.argv)
    print(f"Replies: {replies['model'] or 'written by hand (illustrative)'}")
    for version in ("before", "after"):
        passed = 0
        print(f"\n{version:<14}" + "".join(f"{name:<12}" for name in CHECKS).rstrip())
        for case in CASES:
            result = check(case, replies[version][case.id])
            passed += all(result.values())
            row = "".join(f"{'ok' if result[name] else 'FAIL':<12}" for name in CHECKS)
            print(f"{case.id:<14}{row}".rstrip())
        print(f"{passed} of {len(CASES)} replies pass every check")


if __name__ == "__main__":
    main()
