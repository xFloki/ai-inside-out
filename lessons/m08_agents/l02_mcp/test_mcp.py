"""Tests for m08_agents/l02_mcp. Fast and offline: see lessons/AGENTS.md.

Child processes talk over pipes, not the network, so these tests need no internet.
"""

from __future__ import annotations

import asyncio
import io
import json
import subprocess
import sys

import pytest

from lessons.common.export import read_json
from lessons.common.llm import Message
from lessons.m08_agents.l02_mcp import export, shop
from lessons.m08_agents.l02_mcp.client import META, PROTOCOL_VERSION, McpClient, McpError
from lessons.m08_agents.l02_mcp.host import QUESTION, answer_with_mcp, scripted_demo_llm
from lessons.m08_agents.l02_mcp.server import (
    INVALID_PARAMS,
    METHOD_NOT_FOUND,
    UNSUPPORTED_PROTOCOL_VERSION,
    handle,
    serve,
)

SDK_SERVER = [sys.executable, "-m", "lessons.m08_agents.l02_mcp.sdk_server"]


def ask(method: str, params: dict | None = None, **meta) -> dict:
    return handle(export.request(method, params, **meta))


# ------------------------------------------------------------------ the shop itself


def test_shop_functions():
    assert shop.get_price("helmet") == {"product": "helmet", "price_eur": 45}
    # 3 helmets × 45 + 5 bells × 8 + 1 lock × 25 = 200
    assert shop.monthly_revenue("March") == {"month": "march", "orders": 4, "revenue_eur": 200}
    # 3 pumps × 19 + 2 locks × 25 + 10 bells × 8 = 187
    assert shop.monthly_revenue("april")["revenue_eur"] == 187
    with pytest.raises(ValueError, match="Unknown product 'unicycle'"):
        shop.get_price("unicycle")


# --------------------------------------------------------- the server, one message at a time


def test_discover_describes_the_server():
    result = ask("server/discover")["result"]
    assert result["resultType"] == "complete"
    assert result["supportedVersions"] == ["2026-07-28"]
    assert set(result["capabilities"]) == {"tools", "resources"}
    assert result["_meta"][META + "serverInfo"] == {"name": "corner-bike-shop", "version": "1.0.0"}


def test_tools_list_and_call():
    listed = ask("tools/list")["result"]
    assert [tool["name"] for tool in listed["tools"]] == ["get_price", "monthly_revenue"]
    assert listed["tools"][0]["inputSchema"]["required"] == ["product"]
    assert (listed["ttlMs"], listed["cacheScope"]) == (300_000, "public")
    reply = ask("tools/call", {"name": "monthly_revenue", "arguments": {"month": "march"}})
    result = reply["result"]
    assert result["isError"] is False
    assert result["structuredContent"] == {"month": "march", "orders": 4, "revenue_eur": 200}
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"]


def test_two_kinds_of_failure():
    # The tool ran and failed: a result the model can read.
    failed = ask("tools/call", {"name": "get_price", "arguments": {"product": "unicycle"}})
    assert failed["result"]["isError"] is True
    assert "Unknown product 'unicycle'" in failed["result"]["content"][0]["text"]
    wrong_arguments = ask("tools/call", {"name": "get_price", "arguments": {"item": "bell"}})
    assert wrong_arguments["result"]["isError"] is True
    # The request itself is wrong: a JSON-RPC error and no result.
    unknown = ask("tools/call", {"name": "delete_everything", "arguments": {}})
    assert unknown["error"] == {
        "code": INVALID_PARAMS,
        "message": "Unknown tool: delete_everything",
    }
    assert "result" not in unknown


def test_resources_list_and_read():
    resources = ask("resources/list")["result"]["resources"]
    assert [r["uri"] for r in resources] == [
        "shop://notes.md",
        "shop://orders/april.csv",
        "shop://orders/march.csv",
        "shop://prices.json",
    ]
    read = ask("resources/read", {"uri": "shop://prices.json"})["result"]
    assert read["contents"] == [
        {
            "uri": "shop://prices.json",
            "mimeType": "application/json",
            "text": shop.FILES["prices.json"],
        }
    ]
    missing = ask("resources/read", {"uri": "shop://salaries.csv"})["error"]
    assert missing == {
        "code": INVALID_PARAMS,
        "message": "Resource not found",
        "data": {"uri": "shop://salaries.csv"},
    }


def test_every_request_must_carry_its_metadata():
    no_version = ask("tools/list", protocolVersion=None)
    assert no_version["error"]["code"] == INVALID_PARAMS
    no_capabilities = ask("tools/list", clientCapabilities=None)
    assert no_capabilities["error"]["code"] == INVALID_PARAMS
    future = ask("tools/list", protocolVersion="2030-01-01")["error"]
    assert future["code"] == UNSUPPORTED_PROTOCOL_VERSION
    assert future["data"] == {"supported": ["2026-07-28"], "requested": "2030-01-01"}
    without_client_info = ask("tools/list", clientInfo=None)  # clientInfo is optional
    assert "result" in without_client_info


def test_unknown_methods_notifications_and_the_old_handshake():
    assert ask("prompts/list")["error"]["code"] == METHOD_NOT_FOUND
    hello = {"jsonrpc": "2.0", "id": 7, "method": "initialize", "params": {}}
    refused = handle(hello)
    assert refused["id"] == 7
    assert refused["error"]["code"] == METHOD_NOT_FOUND
    assert "2026-07-28" in refused["error"]["message"]
    # A notification has no id and is never answered.
    assert handle({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {}}) is None


def test_serve_is_one_json_message_per_line():
    lines = [
        json.dumps(export.request("tools/list")),
        "",
        "this is not json",
        json.dumps({"jsonrpc": "2.0", "method": "notifications/cancelled"}),
        json.dumps(export.request("server/discover")),
    ]
    output = io.StringIO()
    serve(io.StringIO("\n".join(lines) + "\n"), output)
    replies = [json.loads(line) for line in output.getvalue().splitlines()]
    assert len(replies) == 3  # the blank line and the notification get no reply
    assert "tools" in replies[0]["result"]
    assert replies[1]["error"]["code"] == -32700
    assert "supportedVersions" in replies[2]["result"]


# ------------------------------------------------------- client and server as two processes


def test_client_talks_to_the_server_over_stdio():
    with McpClient() as client:
        assert client.discover()["supportedVersions"] == [PROTOCOL_VERSION]
        assert [tool["name"] for tool in client.list_tools()] == ["get_price", "monthly_revenue"]
        assert client.call_tool("get_price", {"product": "lock"})["structuredContent"] == {
            "product": "lock",
            "price_eur": 25,
        }
        assert client.read_resource("shop://notes.md") == shop.FILES["notes.md"]
        with pytest.raises(McpError, match="Unknown tool") as caught:
            client.call_tool("delete_everything", {})
        assert caught.value.code == INVALID_PARAMS
        # Requests and responses alternate, ids match, and every request carries its metadata.
        sent = [e["message"] for e in client.log if e["direction"] == "request"]
        received = [e["message"] for e in client.log if e["direction"] == "response"]
        assert [m["id"] for m in sent] == [m["id"] for m in received] == [1, 2, 3, 4, 5]
        assert all(m["params"]["_meta"][META + "protocolVersion"] == "2026-07-28" for m in sent)
    assert client.process.returncode == 0  # closing stdin shut the server down cleanly


def test_host_connects_a_model_to_the_server():
    llm = scripted_demo_llm()
    with McpClient() as client:
        messages = answer_with_mcp(llm, client, QUESTION, attach=("shop://notes.md",))
        methods = [e["message"]["method"] for e in client.log if e["direction"] == "request"]
    assert methods == ["server/discover", "tools/list", "resources/read", "tools/call"]
    assert [m.role for m in messages] == ["system", "user", "assistant", "tool", "assistant"]
    assert "helmets go up to 49 euros" in messages[0].content  # the attached resource
    assert messages[3] == Message.tool("call_1", '{"product": "helmet", "price_eur": 45}')
    # The model was offered exactly the tools the server listed, schemas included.
    offered = llm.calls[0].tools
    assert [tool.name for tool in offered] == ["get_price", "monthly_revenue"]
    assert offered[0].parameters["required"] == ["product"]


# ------------------------------------------------------------ agreement with the official SDK


def test_our_client_talks_to_the_official_sdk_server():
    with McpClient(SDK_SERVER, stderr=subprocess.DEVNULL) as client:
        discovered = client.discover()
        assert PROTOCOL_VERSION in discovered["supportedVersions"]
        assert discovered["_meta"][META + "serverInfo"]["name"] == "corner-bike-shop"
        tools = {tool["name"]: tool for tool in client.list_tools()}
        assert set(tools) == {"get_price", "monthly_revenue"}
        assert tools["get_price"]["inputSchema"]["required"] == ["product"]
        result = client.call_tool("monthly_revenue", {"month": "march"})
        assert json.loads(result["content"][0]["text"])["revenue_eur"] == 200
        failed = client.call_tool("get_price", {"product": "unicycle"})
        assert failed["isError"] is True
        assert client.read_resource("shop://notes.md") == shop.FILES["notes.md"]


def test_the_official_sdk_client_talks_to_our_server():
    from mcp import Client, StdioServerParameters

    async def session() -> None:
        ours = StdioServerParameters(
            command=sys.executable, args=["-m", "lessons.m08_agents.l02_mcp.server"]
        )
        async with Client(ours) as client:
            assert client.protocol_version == PROTOCOL_VERSION
            assert client.server_info.name == "corner-bike-shop"
            listed = await client.list_tools()
            assert [tool.name for tool in listed.tools] == ["get_price", "monthly_revenue"]
            result = await client.call_tool("monthly_revenue", {"month": "march"})
            assert result.structured_content == {"month": "march", "orders": 4, "revenue_eur": 200}
            failed = await client.call_tool("get_price", {"product": "unicycle"})
            assert failed.is_error is True
            read = await client.read_resource("shop://notes.md")
            assert read.contents[0].text == shop.FILES["notes.md"]

    asyncio.run(session())


# ------------------------------------------------------------------------- recording, export


def test_recording_matches_the_code():
    recording = export.load_recording()
    export.check_recording(recording)  # today's server gives every recorded response
    assert {session["id"] for session in recording["sessions"]} == set(export.NOTES)
    legacy = [entry["message"] for entry in recording["legacy"]["log"]]
    assert [m.get("method") for m in legacy] == [
        "initialize",
        None,
        "notifications/initialized",
        "tools/call",
        None,
    ]
    assert legacy[1]["result"]["protocolVersion"] == "2025-11-25"


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "sessions.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    data = read_json(export.LESSON, "sessions")
    price = data["sessions"][0]
    assert [(e["from"], e["to"], e["label"]) for e in price["events"]] == [
        ("user", "host", "question"),
        ("host", "server", "server/discover"),
        ("server", "host", "result"),
        ("host", "server", "tools/list"),
        ("server", "host", "result"),
        ("host", "model", "prompt"),
        ("model", "host", "tool call"),
        ("host", "server", "tools/call"),
        ("server", "host", "result"),
        ("host", "model", "prompt"),
        ("model", "host", "answer"),
        ("host", "user", "answer"),
    ]
    # The second prompt holds what the model read: four chat messages and no JSON-RPC.
    prompts = [e["messages"] for e in price["events"] if e["kind"] == "prompt"]
    assert [m["role"] for m in prompts[0]] == ["system", "user"]
    assert [m["role"] for m in prompts[1]] == ["system", "user", "assistant", "tool"]
    assert prompts[1][3]["content"] == '{"product": "helmet", "price_eur": 45}'
    assert "jsonrpc" not in json.dumps(prompts)
    attached = data["sessions"][3]["events"]
    system = next(e["messages"][0]["content"] for e in attached if e["kind"] == "prompt")
    assert "Attached document shop://notes.md:" in system
    codes = [case["response"].get("error", {}).get("code") for case in data["errors"]]
    assert codes == [-32602, None, -32602, -32022, -32602, -32601, -32601]
