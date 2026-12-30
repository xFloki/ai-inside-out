"""The tests of the app. No model runs here: a stand-in says what the model would say.

This is the first gate of the pipeline, so it holds only what must be true of the app.
"""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from lessons.m15_ai_engineering.l06_from_laptop_to_production import app


# region: unit
def says(answer: str):
    """A stand-in for the model that always gives this answer."""
    return lambda message: (answer, "stand-in")


def test_a_message_without_an_order_is_fine():
    note = app.route("I forgot my password.", says('{"queue": "account", "order": null}'))
    assert (note["queue"], note["order"]) == ("account", None)


@pytest.mark.parametrize(
    ("answer", "problem"),
    [
        ("Sure! That is a shipping question.", "unreadable"),
        ('{"queue": "shipping"}', "unreadable"),
        ('{"queue": "parcels", "order": null}', "no such queue"),
        ('{"queue": "shipping", "order": "91827"}', "invented number"),
    ],
)
def test_a_bad_answer_goes_to_a_person(answer, problem):
    note = app.route("Where is my parcel?", says(answer))
    assert (note["queue"], note["problem"]) == ("person", problem)


# endregion


def test_a_good_answer_goes_through():
    note = app.route("Where is order 58231?", says('{"queue": "shipping", "order": "58231"}'))
    assert (note["queue"], note["order"]) == ("shipping", "58231")


def test_a_model_that_does_not_reply_goes_to_a_person():
    def ask(message):
        raise TimeoutError

    assert app.route("Hello?", ask)["problem"] == "no reply"


@contextmanager
def running(server: HTTPServer):
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


class FakeModel(BaseHTTPRequestHandler):
    """Speaks the same protocol as a model server and always gives the same answer."""

    def do_POST(self) -> None:
        self.server.received = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        content = '{"queue": "shipping", "order": "58231"}'
        reply = {"model": "stand-in", "choices": [{"message": {"content": content}}]}
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())

    def log_message(self, *args: object) -> None:
        pass


def post(url: str, body: dict) -> dict:
    with urllib.request.urlopen(url + "/route", json.dumps(body).encode()) as response:
        return json.load(response)


# region: integration
def test_a_request_travels_through_the_whole_service(monkeypatch, capsys):
    model = HTTPServer(("127.0.0.1", 0), FakeModel)  # port 0: any free one
    with running(model) as model_url, running(app.serve(0)) as url:
        monkeypatch.setenv("MODEL_URL", model_url)
        reply = post(url, {"message": "Where is order 58231?"})

    assert reply == {"queue": "shipping", "order": "58231"}
    assert app.PROMPT in model.received["messages"][0]["content"]
    note = json.loads(capsys.readouterr().out)
    assert note["model"] == "stand-in"


# endregion


def test_health_and_a_request_that_makes_no_sense():
    with running(app.serve(0)) as url:
        with urllib.request.urlopen(url + "/health") as response:
            assert response.status == 200
        with pytest.raises(urllib.error.HTTPError) as error:
            post(url, {"text": "wrong field"})
        assert error.value.code == 400
