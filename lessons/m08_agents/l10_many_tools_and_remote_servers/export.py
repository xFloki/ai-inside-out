"""Write what the page shows. It replays the recording and needs no model.

uv run python -m lessons.m08_agents.l10_many_tools_and_remote_servers.export
"""

from __future__ import annotations

from itertools import combinations

from lessons.common.export import write_json
from lessons.m08_agents.l10_many_tools_and_remote_servers.catalog import REQUESTS, SERVERS
from lessons.m08_agents.l10_many_tools_and_remote_servers.evaluate import SETUPS, kind, run
from lessons.m08_agents.l10_many_tools_and_remote_servers.record import MODEL
from lessons.m08_agents.l10_many_tools_and_remote_servers.remote import (
    CHECKS,
    RIDES,
    TOOLS,
    answer,
    call,
    tokens,
)
from lessons.m08_agents.l10_many_tools_and_remote_servers.search import search

LESSON = "m08_agents/l10_many_tools_and_remote_servers"
NOW = 1_800_000_000  # any fixed moment


def step(s: dict, limit: int) -> dict:
    query = s["args"].get("query", "") if s["tool"] == "search_tools" else None
    found = (
        [t["function"]["name"] for t in search(str(query), limit)] if query is not None else None
    )
    return {"tool": s["tool"], "query": query, "found": found, "tokens": s["tokens"]}


def steps(result: dict, setup: str) -> list[dict]:
    return [step(s, 10 if setup == "better search" else 5) for s in result["steps"]]


def tools_data() -> dict:
    results = {setup: run(setup) for setup in SETUPS}
    return {
        "model": MODEL,
        "servers": {
            server: [{"name": f"{server}_{name}", "description": d} for name, d, _ in rows]
            for server, rows in SERVERS.items()
        },
        "requests": [
            {"text": text, "wanted": wanted, "kind": kind(i)}
            for i, (text, wanted) in enumerate(REQUESTS)
        ],
        "runs": {
            setup: [
                {"picked": r["picked"], "right": r["right"], "steps": steps(r, setup)} for r in rows
            ]
            for setup, rows in results.items()
        },
    }


def door_data() -> dict:
    """What the server answers to each token, for both tools and with every set of checks."""
    outcomes = {}
    for size in range(len(CHECKS) + 1):
        for checks in combinations(CHECKS, size):
            outcomes["+".join(checks)] = {
                tool: {
                    who: answer(*call(tool, arguments, token), NOW, dict(RIDES), checks)[0]
                    for who, token in tokens(NOW).items()
                }
                for tool, arguments in (("list_status", {}), ("close_ride", {"ride": "Kraken"}))
            }
    replies = {}
    for tool, arguments in (("list_status", {}), ("close_ride", {"ride": "Kraken"})):
        replies[tool] = {}
        for who, token in tokens(NOW).items():
            _, headers, body = answer(*call(tool, arguments, token), NOW, dict(RIDES))
            said = body["result"]["content"][0]["text"] if body else headers["WWW-Authenticate"]
            replies[tool][who] = said
    return {
        "scopes": {name: scope for name, (scope, _) in TOOLS.items()},
        "outcomes": outcomes,
        "replies": replies,
    }


def main() -> None:
    print(f"wrote {write_json(LESSON, 'tools', tools_data())}")
    print(f"wrote {write_json(LESSON, 'door', door_data())}")


if __name__ == "__main__":
    main()
