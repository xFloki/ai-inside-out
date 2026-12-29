"""A minimal MCP server, from scratch: JSON-RPC 2.0 over stdin and stdout.

The Model Context Protocol (MCP) lets any AI application use any tool provider
without custom glue: the application (the *client*) and the provider (the *server*)
exchange JSON messages with agreed names. This file implements the server side of
protocol revision 2026-07-28 with the standard library only:

    server/discover   who are you and what can you do?
    tools/list        which tools do you offer?        tools/call      run one
    resources/list    which documents do you offer?    resources/read  fetch one

The transport is the simplest one, *stdio*: the client starts this file as a child
process, writes one JSON message per line to its stdin and reads replies from its
stdout. Try it by hand from the repository root (the reply is one long line):

    echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
      | uv run python -m lessons.m08_agents.l02_mcp.server
"""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from lessons.m08_agents.l02_mcp.shop import FILES, MIME_TYPES, get_price, monthly_revenue

PROTOCOL_VERSION = "2026-07-28"
SERVER_INFO = {"name": "corner-bike-shop", "version": "1.0.0"}
META = "io.modelcontextprotocol/"  # prefix of the metadata keys the protocol reserves

# JSON-RPC error codes: three from JSON-RPC itself and one that MCP defines.
PARSE_ERROR, METHOD_NOT_FOUND, INVALID_PARAMS = -32700, -32601, -32602
UNSUPPORTED_PROTOCOL_VERSION = -32022

# region: catalog
# What the server offers, written out as the JSON the client will receive.
# A tool is a name, a description for the model, and a JSON Schema for its arguments.
TOOLS = [
    {
        "name": "get_price",
        "title": "Price lookup",
        "description": "Look up the current price of one product, in euros.",
        "inputSchema": {
            "type": "object",
            "properties": {"product": {"type": "string", "description": "For example: helmet"}},
            "required": ["product"],
        },
    },
    {
        "name": "monthly_revenue",
        "title": "Monthly revenue",
        "description": "Add up the value of every order in one month (march or april), in euros.",
        "inputSchema": {
            "type": "object",
            "properties": {"month": {"type": "string", "description": "march or april"}},
            "required": ["month"],
        },
    },
]
TOOL_FUNCTIONS = {"get_price": get_price, "monthly_revenue": monthly_revenue}

# A resource is a document with an address (a URI). The scheme "shop://" is our own.
RESOURCES = [
    {"uri": f"shop://{path}", "name": path, "mimeType": MIME_TYPES[path.rsplit(".", 1)[-1]]}
    for path in sorted(FILES)
]
# endregion


class RpcError(Exception):
    """A protocol-level failure, sent back as a JSON-RPC ``error`` instead of a ``result``."""

    def __init__(self, code: int, message: str, data: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code, self.message, self.data = code, message, data


# region: methods
def discover(params: dict[str, Any]) -> dict[str, Any]:
    return {
        "supportedVersions": [PROTOCOL_VERSION],
        "capabilities": {"tools": {}, "resources": {}},
        "instructions": "Prices and orders of the Corner Bike Shop. Amounts are in euros.",
        "ttlMs": 3_600_000,  # the client may cache this answer for an hour
        "cacheScope": "public",
    }


def list_tools(params: dict[str, Any]) -> dict[str, Any]:
    return {"tools": TOOLS, "ttlMs": 300_000, "cacheScope": "public"}


# region: call_tool
def call_tool(params: dict[str, Any]) -> dict[str, Any]:
    name = params.get("name")
    if name not in TOOL_FUNCTIONS:
        raise RpcError(INVALID_PARAMS, f"Unknown tool: {name}")
    try:
        result = TOOL_FUNCTIONS[name](**params.get("arguments", {}))
    except (TypeError, ValueError) as error:
        # The tool ran and failed. That is a *result* the model can read and react to.
        return {"content": [{"type": "text", "text": str(error)}], "isError": True}
    text = json.dumps(result)
    return {
        "content": [{"type": "text", "text": text}],
        "structuredContent": result,
        "isError": False,
    }


# endregion


def list_resources(params: dict[str, Any]) -> dict[str, Any]:
    return {"resources": RESOURCES, "ttlMs": 300_000, "cacheScope": "public"}


def read_resource(params: dict[str, Any]) -> dict[str, Any]:
    uri = params.get("uri", "")
    by_uri = {resource["uri"]: resource for resource in RESOURCES}
    if uri not in by_uri:
        raise RpcError(INVALID_PARAMS, "Resource not found", {"uri": uri})
    resource = by_uri[uri]
    contents = {"uri": uri, "mimeType": resource["mimeType"], "text": FILES[resource["name"]]}
    return {"contents": [contents], "ttlMs": 60_000, "cacheScope": "public"}


METHODS = {
    "server/discover": discover,
    "tools/list": list_tools,
    "tools/call": call_tool,
    "resources/list": list_resources,
    "resources/read": read_resource,
}
# endregion


# region: handle
def check_metadata(params: dict[str, Any]) -> None:
    """MCP is stateless: every request says which protocol version and capabilities it uses."""
    meta = params.get("_meta", {})
    version = meta.get(META + "protocolVersion")
    if version is None or META + "clientCapabilities" not in meta:
        raise RpcError(
            INVALID_PARAMS,
            "Invalid params: _meta must carry protocolVersion and clientCapabilities",
        )
    if version != PROTOCOL_VERSION:
        data = {"supported": [PROTOCOL_VERSION], "requested": version}
        raise RpcError(UNSUPPORTED_PROTOCOL_VERSION, "Unsupported protocol version", data)


def handle(message: dict[str, Any]) -> dict[str, Any] | None:
    """One JSON-RPC message in, one out. Returns ``None`` for a notification (no ``id``)."""
    if "id" not in message:
        return None
    try:
        method, params = message.get("method"), message.get("params", {})
        if method == "initialize":  # how clients opened a connection before 2026-07-28
            raise RpcError(
                METHOD_NOT_FOUND,
                f"This server has no initialize handshake. It speaks MCP {PROTOCOL_VERSION}.",
            )
        if method not in METHODS:
            raise RpcError(METHOD_NOT_FOUND, f"Method not found: {method}")
        check_metadata(params)
        result = METHODS[method](params)
    except RpcError as error:
        failure = {"code": error.code, "message": error.message}
        if error.data is not None:
            failure["data"] = error.data
        return {"jsonrpc": "2.0", "id": message["id"], "error": failure}
    result = {"resultType": "complete", **result, "_meta": {META + "serverInfo": SERVER_INFO}}
    return {"jsonrpc": "2.0", "id": message["id"], "result": result}


# endregion


# region: serve
def serve(stdin: TextIO, stdout: TextIO) -> None:
    """Read one message per line until the client closes the stream. That is the transport."""
    for line in stdin:
        if not line.strip():
            continue
        try:
            reply = handle(json.loads(line))
        except json.JSONDecodeError:
            error = {"code": PARSE_ERROR, "message": "Parse error"}
            reply = {"jsonrpc": "2.0", "id": None, "error": error}
        if reply is not None:
            stdout.write(json.dumps(reply) + "\n")  # never a newline inside a message
            stdout.flush()


# endregion

if __name__ == "__main__":
    serve(sys.stdin, sys.stdout)
