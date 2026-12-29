"""A minimal MCP client, from scratch: start a server, send requests, read replies.

    uv run python -m lessons.m08_agents.l02_mcp.client

The client is the part that lives inside an AI application (the *host*): a chat app,
an IDE, an agent. It needs to know nothing about a server in advance except the
command that starts it.
"""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any

PROTOCOL_VERSION = "2026-07-28"
CLIENT_INFO = {"name": "ai-inside-out-client", "version": "1.0.0"}
META = "io.modelcontextprotocol/"
SERVER_COMMAND = [sys.executable, "-m", "lessons.m08_agents.l02_mcp.server"]


class McpError(Exception):
    """The server answered with a JSON-RPC error."""

    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(f"{message} (code {code})")
        self.code, self.message, self.data = code, message, data


# region: client
class McpClient:
    """Speaks MCP 2026-07-28 to one server over its stdin and stdout."""

    def __init__(self, command: list[str] = SERVER_COMMAND, *, stderr: int | None = None) -> None:
        # The server is a child process. Its stdin and stdout are the whole connection.
        self.process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, text=True
        )
        self.next_id = 0
        self.log: list[dict[str, Any]] = []  # every message, in order, for the page

    # region: request
    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send one request and wait for the reply with the same id."""
        self.next_id += 1
        meta = {
            META + "protocolVersion": PROTOCOL_VERSION,
            META + "clientInfo": CLIENT_INFO,
            META + "clientCapabilities": {},
        }
        message = {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        message["params"] = {**(params or {}), "_meta": meta}
        reply = self.send(message)
        if "error" in reply:
            error = reply["error"]
            raise McpError(error["code"], error["message"], error.get("data"))
        return reply["result"]

    def send(self, message: dict[str, Any]) -> dict[str, Any]:
        """Write one line, read lines until the reply to this message arrives."""
        self.log.append({"direction": "request", "message": message})
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        while True:
            line = self.process.stdout.readline()
            if not line:
                raise ConnectionError("The server closed the connection.")
            reply = json.loads(line)
            self.log.append({"direction": "response", "message": reply})
            if reply.get("id") == message["id"]:
                return reply

    # endregion

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        """Send a notification: a message with no id, which never gets a reply."""
        message = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        self.log.append({"direction": "request", "message": message})
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def discover(self) -> dict[str, Any]:
        return self.request("server/discover")

    def list_tools(self) -> list[dict[str, Any]]:
        return self.request("tools/list")["tools"]

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def list_resources(self) -> list[dict[str, Any]]:
        return self.request("resources/list")["resources"]

    def read_resource(self, uri: str) -> str:
        return self.request("resources/read", {"uri": uri})["contents"][0]["text"]

    def close(self) -> None:
        """Closing the server's stdin is the signal to shut down."""
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
        self.process.stdout.close()

    def __enter__(self) -> McpClient:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


# endregion


def main() -> None:
    with McpClient() as client:
        server = client.discover()
        info = server["_meta"][META + "serverInfo"]
        print(f"server: {info['name']} {info['version']}, MCP {server['supportedVersions'][0]}")
        print(f"capabilities: {sorted(server['capabilities'])}\n")
        for tool in client.list_tools():
            print(f"tool      {tool['name']:<16} {tool['description']}")
        for resource in client.list_resources():
            print(f"resource  {resource['uri']:<28} {resource['mimeType']}")
        result = client.call_tool("monthly_revenue", {"month": "march"})
        print(f"\ntools/call monthly_revenue(march) → {result['content'][0]['text']}")
        failed = client.call_tool("get_price", {"product": "unicycle"})
        print(
            f"tools/call get_price(unicycle)    → isError={failed['isError']}: {failed['content'][0]['text']}"
        )
        print(f"resources/read shop://notes.md    → {client.read_resource('shop://notes.md')!r}")
        print(f"\n{len(client.log)} JSON-RPC messages crossed the pipe.")


if __name__ == "__main__":
    main()
