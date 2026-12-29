"""The Model Context Protocol, just enough of it: a server and a client over stdin and stdout.

The MCP lesson builds this protocol message by message. Here it is packed into two small
classes, so that ``archive_server.py`` and ``notebook_server.py`` only contain their tools
and the agent can use any number of servers without knowing what is in them.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

from lessons.common.llm import ToolSpec
from lessons.m13_capstones.c02_research_agent.archive import ARCHIVE

PROTOCOL_VERSION = "2026-07-28"
META = "io.modelcontextprotocol/"
PACKAGE = "lessons.m13_capstones.c02_research_agent"


def folder_argument() -> Path:
    """The folder named on a server's command line, or the archive of the lesson."""
    folders = [a for a in sys.argv[1:] if not a.startswith("--")]
    return Path(folders[0]) if folders else ARCHIVE


# region: server
@dataclass(frozen=True)
class Tool:
    """What the model is told about a tool, and the function that does the work."""

    name: str
    description: str
    arguments: dict[str, str]  # argument name → what it is; every argument is a string
    run: Callable[..., str]

    def schema(self) -> dict[str, Any]:
        properties = {n: {"type": "string", "description": d} for n, d in self.arguments.items()}
        return {"type": "object", "properties": properties, "required": list(self.arguments)}


class Server:
    """Answers three requests: who are you, which tools do you have, and run this one."""

    def __init__(self, name: str, tools: list[Tool]) -> None:
        self.name = name
        self.tools = {tool.name: tool for tool in tools}

    def handle(self, message: dict[str, Any]) -> dict[str, Any]:
        method, params = message["method"], message.get("params", {})
        if method == "server/discover":
            result = {
                "supportedVersions": [PROTOCOL_VERSION],
                "capabilities": {"tools": {}},
            }
        elif method == "tools/list":
            tools = [
                {"name": t.name, "description": t.description, "inputSchema": t.schema()}
                for t in self.tools.values()
            ]
            result = {"tools": tools}
        elif method == "tools/call" and params.get("name") in self.tools:
            result = self.call(self.tools[params["name"]], params.get("arguments", {}))
        else:
            error = {"code": -32601, "message": f"Unknown method or tool: {method}"}
            return {"jsonrpc": "2.0", "id": message["id"], "error": error}
        result["resultType"] = "complete"
        result["_meta"] = {META + "serverInfo": {"name": self.name, "version": "1.0.0"}}
        return {"jsonrpc": "2.0", "id": message["id"], "result": result}

    def call(self, tool: Tool, arguments: dict[str, Any]) -> dict[str, Any]:
        try:
            text, failed = tool.run(**arguments), False
        except (TypeError, ValueError) as error:
            text, failed = str(error), True  # the model reads this and can try again
        return {"content": [{"type": "text", "text": text}], "isError": failed}

    def serve(self, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
        for line in stdin:  # one JSON message per line, until the client closes the pipe
            stdout.write(json.dumps(self.handle(json.loads(line))) + "\n")
            stdout.flush()


# endregion


# region: client
class Client:
    """Starts one server as a child process and talks to it, one line at a time."""

    def __init__(self, module: str, *arguments: str) -> None:
        command = [sys.executable, "-m", f"{PACKAGE}.{module}", *arguments]
        self.process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8"
        )
        self.next_id = 0

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.next_id += 1
        meta = {META + "protocolVersion": PROTOCOL_VERSION, META + "clientCapabilities": {}}
        message = {
            "jsonrpc": "2.0",
            "id": self.next_id,
            "method": method,
            "params": {**(params or {}), "_meta": meta},
        }
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        reply = json.loads(self.process.stdout.readline())
        if "error" in reply:
            raise RuntimeError(reply["error"]["message"])
        return reply["result"]

    def tools(self) -> list[ToolSpec]:
        listed = self.request("tools/list")["tools"]
        return [ToolSpec(t["name"], t["description"], t["inputSchema"]) for t in listed]

    def call(self, name: str, arguments: dict[str, Any]) -> tuple[str, bool]:
        """Run a tool. Returns the text for the model and whether the tool failed."""
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        return result["content"][0]["text"], result["isError"]

    def close(self) -> None:
        self.process.stdin.close()
        self.process.wait(timeout=5)
        self.process.stdout.close()


# endregion
