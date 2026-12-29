"""Test setup shared by every lesson.

Tests must pass with no internet access, so that they behave the same on a
laptop, in CI and inside an agent's sandbox. This file blocks outgoing network
connections for every test that is not marked ``@pytest.mark.network`` and puts
the Hugging Face libraries in offline mode.

To run the tests that do need the network:

    AIO_ALLOW_NETWORK=1 uv run pytest -m network
"""

from __future__ import annotations

import os
import socket

import pytest

ALLOW_NETWORK = os.environ.get("AIO_ALLOW_NETWORK") == "1"

os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
if not ALLOW_NETWORK:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

_LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_real_connect = socket.socket.connect


def _is_local(address: object) -> bool:
    if isinstance(address, (str, bytes)):  # AF_UNIX path
        return True
    if isinstance(address, tuple) and address:
        return str(address[0]) in _LOOPBACK
    return False


@pytest.fixture(autouse=True)
def _block_network(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail fast, with an explanation, when a test tries to reach the internet."""
    if ALLOW_NETWORK and request.node.get_closest_marker("network"):
        return

    def guarded_connect(self: socket.socket, address: object, *args: object) -> object:
        if _is_local(address):
            return _real_connect(self, address, *args)
        raise RuntimeError(
            f"A test tried to open a network connection to {address!r}. Tests must run offline: "
            "use ScriptedLLM, a small array built in the test, or data already exported under "
            "web/public/data/. If the test truly needs the network, mark it with "
            "@pytest.mark.network (it is then skipped by default)."
        )

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)


@pytest.fixture
def tmp_data_dir(tmp_path, monkeypatch: pytest.MonkeyPatch):
    """Redirect ``lessons.common.export`` to a temporary folder for this test."""
    target = tmp_path / "data"
    monkeypatch.setenv("AIO_DATA_DIR", str(target))
    return target
