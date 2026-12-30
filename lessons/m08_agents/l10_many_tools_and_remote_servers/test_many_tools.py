import json
import time

import pytest

from lessons.common.export import read_json
from lessons.m08_agents.l10_many_tools_and_remote_servers import export
from lessons.m08_agents.l10_many_tools_and_remote_servers.catalog import (
    REQUESTS,
    TOOLS,
    listed,
    server_of,
)
from lessons.m08_agents.l10_many_tools_and_remote_servers.evaluate import NAMES
from lessons.m08_agents.l10_many_tools_and_remote_servers.remote import (
    CHECKS,
    ME,
    Refused,
    answer,
    call,
    check_token,
    make_token,
    post,
    serve,
    tokens,
)
from lessons.m08_agents.l10_many_tools_and_remote_servers.search import (
    SEARCH_TOOL,
    search,
    with_search,
)

NOW = 1_800_000_000


def names(tools):
    return [t["function"]["name"] for t in tools]


def test_a_hundred_tools_and_every_request_has_one():
    assert len(TOOLS) == len(set(NAMES)) == 100
    assert all(wanted in NAMES for _, wanted in REQUESTS)


@pytest.mark.parametrize("servers", [1, 5, 10])
def test_the_needed_tool_is_always_in_the_list(servers):
    for _, wanted in REQUESTS:
        tools = names(listed(wanted, servers))
        assert len(tools) == 10 * servers
        assert wanted in tools
        assert len({server_of(t) for t in tools}) == servers


def test_search_prefers_rare_words():
    assert names(search("export a PDF"))[0] == "files_export_pdf"
    assert names(search("list allergens"))[0] == "kitchen_list_allergens"
    assert search("zebra") == []


def test_the_model_can_search_again_and_only_sees_what_it_found():
    seen = []
    script = iter(
        [
            {"tool": "search_tools", "args": {"query": "zebra"}, "tokens": 1},
            {"tool": "search_tools", "args": {"query": "refund"}, "tokens": 1},
            {"tool": "billing_refund", "args": {}, "tokens": 1},
        ]
    )

    def ask(messages, tools):
        seen.append(names(tools))
        return next(script)

    assert with_search("Give the money back.", ask)["picked"] == "billing_refund"
    assert seen[0] == seen[1] == ["search_tools"]
    assert seen[2] == ["search_tools", *names(search("refund"))]


def test_a_model_that_only_searches_is_stopped():
    reply = {"tool": "search_tools", "args": {"query": "x"}, "tokens": 1}
    result = with_search("Do it.", lambda messages, tools: reply, max_steps=3)
    assert result["picked"] is None
    assert len(result["steps"]) == 3


def test_the_search_tool_is_not_in_the_catalog():
    assert SEARCH_TOOL["function"]["name"] not in NAMES


# --- the door


def refusal(who, scope="read", checks=CHECKS):
    with pytest.raises(Refused) as caught:
        check_token(tokens(NOW)[who], scope, NOW, checks)
    return caught.value.status


def test_each_check_stops_one_token():
    assert refusal("forged") == refusal("expired") == refusal("other server") == 401
    assert refusal("read only", "write") == 403
    assert check_token(tokens(NOW)["read only"], "read", NOW)["sub"] == "ines"


@pytest.mark.parametrize(
    ("who", "check"), [("forged", "signature"), ("expired", "expiry"), ("other server", "audience")]
)
def test_without_its_check_the_token_gets_in(who, check):
    checks = tuple(c for c in CHECKS if c != check)
    assert check_token(tokens(NOW)[who], "write", NOW, checks)


@pytest.mark.parametrize("token", ["", "abc", "a.b.c", "é.é.é"])
def test_nonsense_is_refused(token):
    with pytest.raises(Refused):
        check_token(token, "read", NOW)


def test_changing_the_claims_breaks_the_signature():
    token = make_token({"sub": "ines", "aud": ME, "scope": "read", "exp": NOW + 9})
    head, _, signature = token.split(".")
    other = make_token({"sub": "ines", "aud": ME, "scope": "write", "exp": NOW + 9})
    with pytest.raises(Refused):
        check_token(f"{head}.{other.split('.')[1]}.{signature}", "write", NOW)


def test_the_name_comes_from_the_token_and_not_from_the_arguments():
    rides = {"Kraken": "open"}
    headers, body = call(
        "close_ride", {"ride": "Kraken", "person": "the director"}, tokens(NOW)["read and write"]
    )
    status, _, _ = answer(headers, body, NOW, rides)
    assert status == 200
    assert rides == {"Kraken": "closed by ines"}


def test_headers_and_message_must_agree():
    headers, body = call("list_status", {}, tokens(NOW)["read only"])
    assert answer(headers | {"Mcp-Name": "close_ride"}, body, NOW, {})[0] == 400
    assert answer(headers | {"MCP-Protocol-Version": "2025-06-18"}, body, NOW, {})[0] == 400
    assert answer(headers | {"Origin": "https://evil.example"}, body, NOW, {})[0] == 403
    body["params"]["name"] = "close_ride"  # the scope is read from the message, so this is no trick
    assert answer(headers, body, NOW, {})[0] == 403


def test_the_same_answers_over_a_real_port():
    server = serve()
    url = f"http://127.0.0.1:{server.server_port}/mcp"
    try:
        for who, token in tokens(time.time()).items():
            headers, body = call("close_ride", {"ride": "Kraken"}, token)
            status, challenge, reply = post(url, headers, body)
            assert status == {"read only": 403, "read and write": 200}.get(who, 401)
            assert (reply is None) == (status != 200)
            assert (challenge is None) == (status == 200)
    finally:
        server.shutdown()
        server.server_close()


# --- what the page says


@pytest.mark.parametrize(
    ("name", "build"), [("tools", export.tools_data), ("door", export.door_data)]
)
def test_the_exported_data_is_up_to_date(name, build):
    saved = read_json(export.LESSON, name)
    assert saved == json.loads(json.dumps(build()))


def test_the_words_of_the_query_did_the_work_not_the_longer_list():
    data = read_json(export.LESSON, "tools")

    def held(setup: str, limit: int) -> int:
        return sum(
            any(
                request["wanted"] in names(search(step["query"], limit))
                for step in run["steps"]
                if step["query"]
            )
            for request, run in zip(data["requests"], data["runs"][setup], strict=True)
        )

    assert [held("search", 5), held("search", 10)] == [30, 35]
    assert [held("better search", 5), held("better search", 10)] == [36, 36]
