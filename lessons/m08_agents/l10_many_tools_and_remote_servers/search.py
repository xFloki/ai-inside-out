"""Let the model look for its tools: one search tool in place of a hundred descriptions."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from collections.abc import Callable

from lessons.m08_agents.l10_many_tools_and_remote_servers.catalog import TOOLS

Ask = Callable[[list[dict], list[dict]], dict]  # messages and tools in, the reply out

SYSTEM = (
    "You are the assistant of the office of a theme park. "
    "Do what the user asks by calling exactly one tool."
)
SYSTEM_SEARCH = (
    "You are the assistant of the office of a theme park. Do what the user asks by calling "
    "exactly one tool. You do not see the tools yet: find them with search_tools. There are "
    f"{len(TOOLS)} tools for: calendar, mail, chat, files, helpdesk, billing, entrance tickets, "
    "rides, staff, kitchen."
)

HINT = (
    " Search for the action and the thing, as in 'cancel order' or 'show weather', and not only "
    "for the area. If nothing fits, search again with other words before you ask the user."
)

SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "search_tools",
        "description": "Search the tool catalog. The best matches become available to you.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What the tool should do"}},
            "required": ["query"],
        },
    },
}


# region: search
def words(text: str) -> list[str]:
    return [w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower())]


def text_of(tool: dict) -> str:
    f = tool["function"]
    return f"{f['name']} {f['description']} {' '.join(f['parameters']['properties'])}"


INDEX = [set(words(text_of(tool))) for tool in TOOLS]
SEEN_IN = Counter(word for tool_words in INDEX for word in tool_words)


def search(query: str, limit: int = 5) -> list[dict]:
    """The tools that share the most words with the query. A rare word counts for more."""

    def score(i: int) -> float:
        shared = set(words(query)) & INDEX[i]
        return sum(math.log(len(TOOLS) / SEEN_IN[word]) for word in shared)

    best = sorted(range(len(TOOLS)), key=score, reverse=True)[:limit]
    return [TOOLS[i] for i in best if score(i) > 0]


# endregion


def with_all(request: str, tools: list[dict], ask: Ask) -> dict:
    """The usual way: every tool is in the prompt."""
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": request}]
    reply = ask(messages, tools)
    return {"picked": reply["tool"], "steps": [reply]}


def search_call(query: str, number: int) -> dict:
    """The model's own call, put back into the conversation in the form it was made."""
    function = {"name": "search_tools", "arguments": json.dumps({"query": query})}
    call = {"id": f"call_{number}", "type": "function", "function": function}
    return {"role": "assistant", "content": "", "tool_calls": [call]}


def search_result(names: str, number: int) -> dict:
    content = f"Found: {names}. Call one of them, or search again with other words."
    return {"role": "tool", "tool_call_id": f"call_{number}", "content": content}


# region: with_search
def with_search(request: str, ask: Ask, limit: int = 5, hint: str = "", max_steps: int = 4) -> dict:
    system = SYSTEM_SEARCH + hint
    messages = [{"role": "system", "content": system}, {"role": "user", "content": request}]
    tools, steps = [SEARCH_TOOL], []
    while len(steps) < max_steps:
        reply = ask(messages, tools)
        steps.append(reply)
        if reply["tool"] != "search_tools":
            return {"picked": reply["tool"], "steps": steps}
        query = str(reply["args"].get("query", ""))
        found = search(query, limit)
        tools = [SEARCH_TOOL, *found]  # what the next call can see
        names = ", ".join(t["function"]["name"] for t in found) or "nothing"
        messages += [search_call(query, len(steps)), search_result(names, len(steps))]
    return {"picked": None, "steps": steps}


# endregion
