"""An agent-to-agent exchange in the shape of the A2A protocol, in process.

``delegate`` in ``agents.py`` works because the lead and its subagents live in one
program. An agent run by another team, in another language, on another server needs
an agreed wire format instead. The Agent2Agent (A2A) protocol is one: an agent
publishes an **Agent Card** that says what it can do and where to reach it, a client
sends it a **Message**, and it answers with a **Task** that carries a status and
the results as **Artifacts**.

This file shows those three objects and one ``SendMessage`` round trip, with no
network: the "remote" agent is this lesson's research subagent behind a function.
The names follow version 1.0 of the specification (operations ``SendMessage``,
``GetTask``, ``CancelTask`` and others; states such as ``TASK_STATE_COMPLETED``),
with field names in the camelCase JSON form of its ``a2a.proto``. It is a picture
of the protocol, not an implementation: there is no streaming, no authentication
and no task store. Check https://a2a-protocol.org before talking to a real server.

    uv run python -m lessons.m08_agents.l05_multi_agent.a2a
"""

from __future__ import annotations

import json

from lessons.common.llm import ScriptedLLM
from lessons.m08_agents.l05_multi_agent.agents import Trace, run_agent, timed_tool
from lessons.m08_agents.l05_multi_agent.tasks import (
    READ_DOC,
    READ_SECONDS,
    WORKER,
    document,
    policy,
)

# region: card
#: Served at https://<host>/.well-known/agent-card.json so that clients can discover the agent.
AGENT_CARD = {
    "name": "Model facts agent",
    "description": "Looks up the license, download size and languages of an embedding model.",
    "version": "1.0.0",
    "supportedInterfaces": [
        {
            "url": "https://agents.example/model-facts",
            "protocolBinding": "JSONRPC",
            "protocolVersion": "1.0",
        }
    ],
    "capabilities": {"streaming": False},
    "defaultInputModes": ["text/plain"],
    "defaultOutputModes": ["text/plain"],
    "skills": [
        {
            "id": "model-facts",
            "name": "Model facts",
            "description": "Given the name of an embedding model, returns its key facts in one line.",
            "tags": ["research", "embeddings"],
        }
    ],
}
# endregion


# region: send_message
def send_message(request: dict) -> dict:
    """Handle one ``SendMessage`` request: run the agent, answer with a Task."""
    message = request["params"]["message"]
    brief = "\n".join(part["text"] for part in message["parts"] if "text" in part)
    tools = {"read_doc": timed_tool(READ_DOC, document, READ_SECONDS)}
    llm = ScriptedLLM(default=policy)
    answer, _ = run_agent(llm, "remote", WORKER, brief, tools, Trace())
    artifact = {"artifactId": "artifact-1", "name": "facts", "parts": [{"text": answer}]}
    task = {
        "id": "task-1",
        "contextId": "context-1",
        "status": {"state": "TASK_STATE_COMPLETED"},
        "artifacts": [artifact],
    }
    return {"jsonrpc": "2.0", "id": request["id"], "result": {"task": task}}


# endregion


def request_for(text: str) -> dict:
    """What a client sends: one user message, wrapped in JSON-RPC."""
    message = {"messageId": "message-1", "role": "ROLE_USER", "parts": [{"text": text}]}
    return {"jsonrpc": "2.0", "id": 1, "method": "SendMessage", "params": {"message": message}}


def main() -> None:
    request = request_for(
        "Objective: Find the license, download size and languages of Brisk-Embed."
    )
    print("Agent Card skills:", [skill["id"] for skill in AGENT_CARD["skills"]])
    print("-> request")
    print(json.dumps(request, indent=2))
    print("<- response")
    print(json.dumps(send_message(request), indent=2))


if __name__ == "__main__":
    main()
