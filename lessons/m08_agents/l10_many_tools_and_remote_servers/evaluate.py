"""Forty requests, with 10, 50 or 100 tools in the prompt, and with a search.

uv run python -m lessons.m08_agents.l10_many_tools_and_remote_servers.evaluate
"""

from __future__ import annotations

from lessons.m08_agents.l10_many_tools_and_remote_servers.catalog import (
    REQUESTS,
    TOOLS,
    listed,
)
from lessons.m08_agents.l10_many_tools_and_remote_servers.record import replay
from lessons.m08_agents.l10_many_tools_and_remote_servers.search import (
    HINT,
    Ask,
    with_all,
    with_search,
)

SETUPS = ("10", "50", "100", "search", "better search")
NAMES = [t["function"]["name"] for t in TOOLS]
KINDS = ("same words", "close neighbor", "other words")


def kind(index: int) -> str:
    return KINDS[0] if index < 12 else KINDS[1] if index < 28 else KINDS[2]


def run(setup: str, ask: Ask = replay) -> list[dict]:
    results: dict[int, dict] = {}
    # In the order of the catalog, so that a real server reads each list of tools only once.
    order = sorted(range(len(REQUESTS)), key=lambda i: NAMES.index(REQUESTS[i][1]))
    for i in order:
        request, wanted = REQUESTS[i]
        if setup == "search":
            result = with_search(request, ask)
        elif setup == "better search":
            result = with_search(request, ask, limit=10, hint=HINT)
        else:
            result = with_all(request, listed(wanted, int(setup) // 10), ask)
        tokens = sum(step["tokens"] for step in result["steps"])
        right = result["picked"] == wanted
        results[i] = {"kind": kind(i), "wanted": wanted, "right": right, "tokens": tokens} | result
    return [results[i] for i in range(len(REQUESTS))]


def main() -> None:
    for setup in SETUPS:
        results = run(setup)
        tokens = sum(r["tokens"] for r in results) / len(results)
        by_kind = [sum(r["right"] for r in results if r["kind"] == k) for k in KINDS]
        print(f"{setup:>13}  right {sum(by_kind)} of 40 {by_kind}  tokens read {tokens:,.0f}")


if __name__ == "__main__":
    main()
