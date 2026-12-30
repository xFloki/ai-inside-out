"""A remote MCP server that wants to know who is asking. Standard library only.

The transport is Streamable HTTP, protocol revision 2026-07-28: every message is one POST, and the
token travels in the ``Authorization`` header of each one. ``answer`` is the server as a plain
function; ``serve`` puts it behind a real port on this computer.

    uv run python -m lessons.m08_agents.l10_many_tools_and_remote_servers.remote

The token is a small signed JSON (the HS256 form of a JWT). It is here to be read, not to be used:
a real server uses a library, and checks a signature that only the login service can make.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = "2026-07-28"
META = "io.modelcontextprotocol/"
ME = "https://rides.fogharbor.example/mcp"
METADATA = "https://rides.fogharbor.example/.well-known/oauth-protected-resource/mcp"
SECRET = b"only the login service and this server know this"
CHECKS = ("signature", "expiry", "audience", "scope")


# region: token
def encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sign(text: str, secret: bytes) -> str:
    return encode(hmac.new(secret, text.encode(), hashlib.sha256).digest())


def make_token(claims: dict, secret: bytes = SECRET) -> str:
    """What the login service does after the person has said yes."""
    text = encode(b'{"alg":"HS256"}') + "." + encode(json.dumps(claims).encode())
    return text + "." + sign(text, secret)


# endregion


class Refused(Exception):
    def __init__(self, status: int, error: str, scope: str = "") -> None:
        super().__init__(error)
        self.status, self.error, self.scope = status, error, scope


# region: check
def check_token(token: str, scope: str, now: float, checks: tuple[str, ...] = CHECKS) -> dict:
    """Who is asking, or a refusal. ``checks`` can leave one out to see what gets through."""
    try:
        text, signature = token.rsplit(".", 1)
        claims = json.loads(decode(text.split(".")[1]))
    except (ValueError, IndexError):
        raise Refused(401, "invalid_token") from None
    if "signature" in checks and not hmac.compare_digest(signature, sign(text, SECRET)):
        raise Refused(401, "invalid_token")  # somebody wrote or changed it
    if "expiry" in checks and claims["exp"] <= now:
        raise Refused(401, "invalid_token")  # too old
    if "audience" in checks and claims["aud"] != ME:
        raise Refused(401, "invalid_token")  # made for another server
    if "scope" in checks and scope not in claims["scope"].split():
        raise Refused(403, "insufficient_scope", scope)  # a real token that may not do this
    return claims


# endregion

RIDES = {"Kraken": "open", "Ghost Tram": "open"}
TOOLS = {
    "list_status": ("read", "Show which rides are open."),
    "close_ride": ("write", "Close a ride to visitors at once."),
}


def run_tool(name: str, arguments: dict, person: str, rides: dict[str, str]) -> str:
    if name == "close_ride":
        rides[arguments["ride"]] = f"closed by {person}"  # the name comes from the token
    return json.dumps(rides)


def check_headers(headers: dict[str, str], body: dict) -> tuple[int, str] | None:
    """The headers repeat part of the message, and both must say the same."""
    params = body["params"]
    version = params.get("_meta", {}).get(META + "protocolVersion")
    wanted = {"MCP-Protocol-Version": version, "Mcp-Method": body["method"]}
    wanted["Mcp-Name"] = params.get("name")
    if any(headers.get(name) != value for name, value in wanted.items()):
        return -32020, "HeaderMismatch"
    return None if version == VERSION else (-32022, "Unsupported protocol version")


# region: answer
def answer(
    headers: dict[str, str],
    body: dict,
    now: float,
    rides: dict[str, str],
    checks: tuple[str, ...] = CHECKS,
) -> tuple[int, dict[str, str], dict | None]:
    """One POST in; the status, the headers and the body out."""
    if headers.get("Origin"):
        return 403, {}, None  # a web page in some browser is trying; no page may use this server
    name = body["params"].get("name")
    tool = TOOLS.get(name)
    scope = tool[0] if tool else "read"
    try:
        kind, _, token = headers.get("Authorization", "").partition(" ")
        if kind != "Bearer":
            raise Refused(401, "", scope)
        person = check_token(token, scope, now, checks)["sub"]
    except Refused as refusal:
        parts = [f'resource_metadata="{METADATA}"']
        parts += [f'error="{refusal.error}"'] if refusal.error else []
        parts += [f'scope="{refusal.scope}"'] if refusal.scope else []
        return refusal.status, {"WWW-Authenticate": "Bearer " + ", ".join(parts)}, None
    if problem := check_headers(headers, body):
        return 400, {}, failure(body, *problem)
    if body["method"] != "tools/call":
        return 404, {}, failure(body, -32601, f"Method not found: {body['method']}")
    if not tool:
        return 200, {}, failure(body, -32602, f"Unknown tool: {name}")
    text = run_tool(name, body["params"].get("arguments", {}), person, rides)
    result = {"resultType": "complete", "content": [{"type": "text", "text": text}]}
    return 200, {}, {"jsonrpc": "2.0", "id": body["id"], "result": result}


# endregion


def failure(body: dict, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": body.get("id"), "error": {"code": code, "message": message}}


def call(name: str, arguments: dict, token: str | None) -> tuple[dict[str, str], dict]:
    """The request a client sends: the message, and the headers that repeat part of it."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": VERSION,
        "Mcp-Method": "tools/call",
        "Mcp-Name": name,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    meta = {META + "protocolVersion": VERSION, META + "clientCapabilities": {}}
    params = {"name": name, "arguments": arguments, "_meta": meta}
    return headers, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}


def tokens(now: float) -> dict[str, str | None]:
    """Six visitors at the door."""
    claims = {"sub": "ines", "aud": ME, "scope": "read write", "exp": now + 3600}
    return {
        "none": None,
        "forged": make_token(claims | {"sub": "director"}, b"a guess"),
        "expired": make_token(claims | {"exp": now - 86_400}),
        "other server": make_token(claims | {"aud": "https://calendar.fogharbor.example/mcp"}),
        "read only": make_token(claims | {"scope": "read"}),
        "read and write": make_token(claims),
    }


def serve(port: int = 0) -> ThreadingHTTPServer:
    """Start the server on this computer only. Port 0 takes any free one."""
    rides = dict(RIDES)

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            status, headers, reply = answer(self.headers, body, time.time(), rides)
            data = json.dumps(reply).encode() if reply else b""
            self.send_response(status)
            for name, value in {**headers, "Content-Length": str(len(data))}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def post(url: str, headers: dict[str, str], body: dict) -> tuple[int, str | None, dict | None]:
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, None, json.load(response)
    except urllib.error.HTTPError as error:
        data = error.read()
        return error.code, error.headers["WWW-Authenticate"], json.loads(data) if data else None


def main() -> None:
    server = serve()
    url = f"http://127.0.0.1:{server.server_port}/mcp"
    for who, token in tokens(time.time()).items():
        status, challenge, reply = post(url, *call("close_ride", {"ride": "Kraken"}, token))
        said = reply["result"]["content"][0]["text"] if reply else challenge.split(", ", 1)[1:]
        print(f"{who:15} {status}  {said}")
    server.shutdown()
    server.server_close()


if __name__ == "__main__":
    main()
