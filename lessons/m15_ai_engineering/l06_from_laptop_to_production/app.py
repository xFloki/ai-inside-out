"""The help desk router of a game store: one model call behind an HTTP address.

A message comes in. The model picks a queue and copies the order number, and ordinary code
checks what it wrote. If the check fails, a person gets the message. The caller sees status 200
either way, so only the note that the service writes says what happened.

    MODEL_URL=http://localhost:8081 python app.py

It uses the standard library alone. Everything that differs between a laptop, the pipeline and
production comes from the environment, so all three run the same container.
"""

from __future__ import annotations

import json
import os
import time
import urllib.request
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

QUEUES = ("billing", "shipping", "technical", "account")
PROMPT = (Path(__file__).parent / "prompt.txt").read_text(encoding="utf-8")


# region: route
def check(answer: str, message: str) -> str | None:
    """What is wrong with the model's answer, if this code can tell."""
    try:
        fields = json.loads(answer)
        queue, order = fields["queue"], fields["order"]
    except (ValueError, KeyError, TypeError):
        return "unreadable"
    if queue not in QUEUES:
        return "no such queue"
    if order is not None and str(order) not in message:
        return "invented number"
    return None


def route(message: str, ask: Callable[[str], tuple[str, str]]) -> dict:
    """Sort one message, and note everything needed to explain it later."""
    try:
        answer, model = ask(message)
        problem = check(answer, message)
    except OSError:  # no connection, an error status or no reply in time
        answer, model, problem = "", None, "no reply"
    queue, order = "person", None
    if problem is None:
        fields = json.loads(answer)
        queue, order = fields["queue"], fields["order"]
    return {
        "message": message,
        "model": model,
        "answer": answer,
        "problem": problem,
        "queue": queue,
        "order": None if order is None else str(order),
    }


# endregion


# region: ask
def ask_model(message: str) -> tuple[str, str]:
    """The answer, and the name of the model that gave it."""
    body = {
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": f"Message: {message}"},
        ],
        "temperature": 0,
        "max_tokens": 40,
    }
    request = urllib.request.Request(
        os.environ["MODEL_URL"] + "/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + os.environ.get("MODEL_KEY", ""),
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    return reply["choices"][0]["message"]["content"], reply["model"]


# endregion


class Handler(BaseHTTPRequestHandler):
    """GET /health says that the service is up. POST /route sorts one message."""

    def do_GET(self) -> None:
        self.reply(200 if self.path == "/health" else 404, {})

    # region: post
    def do_POST(self) -> None:
        size = int(self.headers.get("Content-Length", 0))
        try:
            message = str(json.loads(self.rfile.read(size))["message"])
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"error": 'send {"message": "…"}'})
        start = time.perf_counter()
        note = route(message, ask_model)
        note["ms"] = round((time.perf_counter() - start) * 1000)
        print(json.dumps(note, ensure_ascii=False), flush=True)  # one line for each request
        self.reply(200, {"queue": note["queue"], "order": note["order"]})

    # endregion

    def reply(self, status: int, body: dict) -> None:
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args: object) -> None:
        """The server's own log stays quiet: every request already leaves a line."""


def serve(port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("", port), Handler)


if __name__ == "__main__":
    serve(int(os.environ.get("PORT", "8000"))).serve_forever()
