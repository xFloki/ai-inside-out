"""Record real MCP sessions. Slow (it loads a model): run it by hand.

    uv run python -m lessons.m08_agents.l02_mcp.record

Writes ``recordings.json`` next to this file, with two things the page shows:

1. Four questions answered end to end: a real small model (``Qwen/Qwen3-1.7B`` on CPU,
   greedy decoding) inside the host of ``host.py``, talking to the from-scratch server of
   ``server.py`` through the from-scratch client of ``client.py``. Every JSON-RPC message
   and every model reply is kept, in order.
2. The older ``initialize`` handshake, recorded against the official SDK server of
   ``sdk_server.py``, which still speaks it.

``export.py`` turns the committed recording into the page's data. About a minute on 4 CPU cores.
"""

from __future__ import annotations

import json
import sys
from importlib.metadata import version
from pathlib import Path

from lessons.common.llm import Completion, LocalLLM
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l02_mcp.client import CLIENT_INFO, McpClient
from lessons.m08_agents.l02_mcp.host import answer_with_mcp

MODEL = "Qwen/Qwen3-1.7B"
RECORDINGS = Path(__file__).with_name("recordings.json")
SDK_SERVER_COMMAND = [sys.executable, "-m", "lessons.m08_agents.l02_mcp.sdk_server"]
LEGACY_VERSION = "2025-11-25"

#: id, question, and the resources the host attaches before asking the model.
QUESTIONS = [
    ("price", "What does a helmet cost at the moment?", ()),
    ("revenue", "How much did the shop take in March?", ()),
    ("unknown_product", "What does a unicycle cost?", ()),
    ("attached_resource", "What changes for helmets in May?", ("shop://notes.md",)),
]


def record_session(llm: LocalLLM, question: str, attach: tuple[str, ...]) -> dict:
    with McpClient() as client:

        def keep(completion: Completion) -> None:
            # Model replies go into the same log as the JSON-RPC messages, so order is kept.
            client.log.append({"direction": "model", "message": completion.message.to_dict()})

        messages = answer_with_mcp(llm, client, question, attach=attach, on_completion=keep)
        return {
            "question": question,
            "attach": list(attach),
            "answer": messages[-1].content,
            "log": client.log,
        }


def record_legacy_handshake() -> list[dict]:
    """How a connection opened before 2026-07-28: initialize, initialized, then requests."""
    with McpClient(SDK_SERVER_COMMAND) as client:
        hello = {"protocolVersion": LEGACY_VERSION, "capabilities": {}, "clientInfo": CLIENT_INFO}
        client.send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": hello})
        client.notify("notifications/initialized")
        call = {"name": "get_price", "arguments": {"product": "bell"}}
        client.send({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": call})
        return client.log


def main() -> None:
    seed_everything(0)
    llm = LocalLLM(MODEL)
    sessions = []
    for session_id, question, attach in QUESTIONS:
        print(f"recording {session_id} …", flush=True)
        sessions.append({"id": session_id, **record_session(llm, question, attach)})
    recording = {
        "model": MODEL,
        "hardware": "4 CPU cores, no GPU",
        "decoding": "greedy (temperature 0)",
        "sessions": sessions,
        "legacy": {"sdk": f"mcp {version('mcp')}", "log": record_legacy_handshake()},
    }
    RECORDINGS.write_text(json.dumps(recording, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {RECORDINGS}")


if __name__ == "__main__":
    main()
