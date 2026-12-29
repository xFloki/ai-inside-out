"""Export the data that the "Model Context Protocol" page shows.

    uv run python -m lessons.m08_agents.l02_mcp.export

Writes to web/public/data/m08_agents/l02_mcp/. Running it twice gives identical files.

The sessions come from ``recordings.json`` (see ``record.py``). This script does not load
a model or start a process. It replays every recorded request through ``server.handle``
and refuses to export if today's server would answer differently. The table of errors is
produced here, live, by sending bad requests to the same function.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l02_mcp.client import CLIENT_INFO, META, PROTOCOL_VERSION
from lessons.m08_agents.l02_mcp.host import system_prompt, tool_text
from lessons.m08_agents.l02_mcp.server import RESOURCES, TOOLS, handle

LESSON = "m08_agents/l02_mcp"
SEED = 0
RECORDINGS = Path(__file__).with_name("recordings.json")

#: Title and takeaway of each recorded session.
NOTES = {
    "price": (
        "A tool call, end to end",
        "The model asks for get_price. The host turns that into tools/call, and the result travels back the same way.",
    ),
    "revenue": (
        "A tool that does the hard part",
        "One call returns the March total, 200 euros. The arithmetic happens in the server's code, not in the model.",
    ),
    "unknown_product": (
        "The tool reports an error",
        "The call succeeds as a message and fails as a tool: isError is true, and the model reads the reason and explains it.",
    ),
    "attached_resource": (
        "A resource instead of a tool",
        "The host reads shop://notes.md and puts it in the prompt. The model answers from the document and calls nothing.",
    ),
}


def load_recording() -> dict[str, Any]:
    return json.loads(RECORDINGS.read_text())


def check_recording(recording: dict[str, Any]) -> None:
    """Every recorded request, sent to today's server, must give the recorded response."""
    for session in recording["sessions"]:
        requests = [e["message"] for e in session["log"] if e["direction"] == "request"]
        responses = [e["message"] for e in session["log"] if e["direction"] == "response"]
        for request, response in zip(requests, responses, strict=True):
            if handle(request) != response:
                raise ValueError(
                    f"{session['id']}: {request['method']} is answered differently now"
                )


def label(message: dict[str, Any]) -> str:
    if "method" in message:
        return message["method"]
    return "error" if "error" in message else "result"


def to_events(session: dict[str, Any]) -> list[dict[str, Any]]:
    """The session as arrows between four parties: user, host, model and server.

    A prompt arrow carries the chat messages the host had built at that moment. They are
    rebuilt here from the recorded responses with the host's own two helpers, so the page
    shows what the model read: plain messages, and no JSON-RPC anywhere.
    """
    question = {"from": "user", "to": "host", "kind": "chat", "label": "question"}
    events: list[dict[str, Any]] = [{**question, "text": session["question"]}]
    tools_offered: list[str] = []
    server: dict[str, Any] = {}
    documents: dict[str, str] = {}
    chat: list[dict[str, Any]] = []  # the messages after the system prompt
    waiting: list[dict[str, Any]] = []  # tool calls of the model that have no result yet
    for entry in session["log"]:
        message = entry["message"]
        if entry["direction"] == "request":
            arrow = {"from": "host", "to": "server", "kind": "request"}
            events.append({**arrow, "label": label(message), "message": message})
        elif entry["direction"] == "response":
            result = message.get("result", {})
            if "supportedVersions" in result:
                server = result
            if "tools" in result:
                tools_offered = [tool["name"] for tool in result["tools"]]
            for document in result.get("contents", []):
                documents[document["uri"]] = document["text"]
            if "content" in result and waiting:
                call = waiting.pop(0)
                chat.append(
                    {"role": "tool", "tool_call_id": call["id"], "content": tool_text(result)}
                )
            arrow = {"from": "server", "to": "host", "kind": "response"}
            events.append({**arrow, "label": label(message), "message": message})
        else:  # a reply of the model: first the host's prompt goes out, then the reply returns
            if not chat:
                chat.append({"role": "user", "content": session["question"]})
            system = {"role": "system", "content": system_prompt(server, documents)}
            prompt = {"from": "host", "to": "model", "kind": "prompt", "label": "prompt"}
            events.append({**prompt, "tools": tools_offered, "messages": [system, *chat]})
            calls = message.get("tool_calls", [])
            reply = {"from": "model", "to": "host", "kind": "reply", "message": message}
            events.append({**reply, "label": "tool call" if calls else "answer"})
            chat.append(message)
            waiting = list(calls)
    answer = {"from": "host", "to": "user", "kind": "chat", "label": "answer"}
    events.append({**answer, "text": session["answer"]})
    return events


def request(method: str, params: dict[str, Any] | None = None, **meta: Any) -> dict[str, Any]:
    """A well-formed request, like the client builds. ``meta`` overrides metadata fields."""
    fields = {
        "protocolVersion": PROTOCOL_VERSION,
        "clientInfo": CLIENT_INFO,
        "clientCapabilities": {},
    }
    fields.update(meta)
    metadata = {META + key: value for key, value in fields.items() if value is not None}
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": {**(params or {}), "_meta": metadata},
    }


def error_cases() -> list[dict[str, Any]]:
    """Bad requests and what the server of this lesson answers, computed now."""
    legacy_hello = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": CLIENT_INFO}
    cases = [
        (
            "Unknown tool",
            "A protocol error: the request itself is wrong, so there is no result at all.",
            request("tools/call", {"name": "delete_everything", "arguments": {}}),
        ),
        (
            "The tool fails",
            "Not a protocol error. The request was fine, so it gets a result, flagged isError, that the model can read.",
            request("tools/call", {"name": "get_price", "arguments": {"product": "unicycle"}}),
        ),
        (
            "Unknown resource",
            "Invalid params, with the URI echoed back in data.",
            request("resources/read", {"uri": "shop://salaries.csv"}),
        ),
        (
            "Unsupported version",
            "The server lists what it does speak, and the client can retry with one of those.",
            request("tools/list", protocolVersion="2030-01-01"),
        ),
        (
            "Missing metadata",
            "A stateless server cannot guess the version from an earlier message, so every request must say it.",
            request("tools/list", protocolVersion=None),
        ),
        (
            "Unknown method",
            "The JSON-RPC answer to a method the server does not implement.",
            request("prompts/list"),
        ),
        (
            "An old client says hello",
            "Before 2026-07-28 a connection began with initialize. This server only speaks the newer revision and says so.",
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": legacy_hello},
        ),
    ]
    return [
        {"title": title, "note": note, "request": message, "response": handle(message)}
        for title, note, message in cases
    ]


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    seed_everything(SEED)
    recording = load_recording()
    check_recording(recording)
    sessions = []
    for session in recording["sessions"]:
        title, note = NOTES[session["id"]]
        header = {"id": session["id"], "title": title, "note": note, "attach": session["attach"]}
        sessions.append({**header, "events": to_events(session)})
    legacy_events = [
        {
            "from": "host" if entry["direction"] == "request" else "server",
            "to": "server" if entry["direction"] == "request" else "host",
            "kind": entry["direction"],
            "label": label(entry["message"]),
            "message": entry["message"],
        }
        for entry in recording["legacy"]["log"]
    ]
    return {
        "protocolVersion": PROTOCOL_VERSION,
        "model": recording["model"],
        "hardware": recording["hardware"],
        "decoding": recording["decoding"],
        "tools": TOOLS,
        "resources": RESOURCES,
        "sessions": sessions,
        "errors": error_cases(),
        "legacy": {"sdk": recording["legacy"]["sdk"], "events": legacy_events},
    }


def main() -> None:
    path = write_json(LESSON, "sessions", build(), seed=SEED)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
