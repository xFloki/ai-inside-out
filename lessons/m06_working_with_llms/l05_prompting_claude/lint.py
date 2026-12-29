"""A linter for requests: it finds the eight problems of this lesson without a model.

    uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.lint

Two of them make the API refuse the request. The other six are advice, and a linter can
only point at the pattern. Whether a repair helps your task is a question for a test.
"""

from __future__ import annotations

import re
from typing import Any

from lessons.m06_working_with_llms.l05_prompting_claude.request import QUESTION, build_request

#: These two return HTTP 400 on Claude Opus 5.6 (migration guide, read on 2026-12-29).
REJECTED = ("sampling", "prefill")

MESSAGES = {
    "role": "the system prompt does not say who reads the answer or where it goes",
    "sampling": "temperature, top_p and top_k are not accepted",
    "reason": "a rule in capitals, without a reason",
    "positive": "the format says only what not to do",
    "prefill": "the last message can't be the start of Claude's answer",
    "tags": "documents and question are not marked",
    "last": "the question comes before the documents",
    "examples": "no examples of a good answer",
}


# region: lint
def lint(request: dict[str, Any], question: str) -> list[str]:
    """The ids of the problems found, in the order of ``MESSAGES``."""
    system, messages = request["system"], request["messages"]
    user = messages[0]["content"]
    asked_at, documents_at = user.index(question), user.index("Unused items")
    rules = re.sub(r"<examples>.*</examples>", "", system, flags=re.DOTALL)
    found = {
        "sampling": any(name in request for name in ("temperature", "top_p", "top_k")),
        "prefill": messages[-1]["role"] == "assistant",
        "role": "You are a helpful assistant" in rules,
        "reason": len(re.findall(r"\b[A-Z]{4,}\b", rules)) >= 2,
        "positive": "Don't" in rules and "Write" not in rules,
        "tags": "<document" not in user,
        "last": asked_at < documents_at,
        "examples": system.count("<example>") < 3,
    }
    return [name for name in MESSAGES if found[name]]


# endregion


def main() -> None:
    for title, request in (
        ("before", build_request(QUESTION, fixes=())),
        ("repaired", build_request(QUESTION)),
    ):
        found = lint(request, QUESTION)
        print(f"{title}: {len(found)} problems")
        for name in found:
            kind = "error " if name in REJECTED else "advice"
            print(f"  {kind}  {name:<9} {MESSAGES[name]}")


if __name__ == "__main__":
    main()
