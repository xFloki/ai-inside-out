"""Tests for the real backends of ``lessons.common.llm``. All of them run offline.

``OpenAICompatibleLLM`` is tested against a tiny chat-completions server on localhost,
so the real ``openai`` client and the real wire format are exercised. ``AnthropicLLM`` is
tested with a stand-in client that records the request and returns typed blocks. The one
test that loads real weights is marked ``slow`` and skips when the model is not cached.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import pytest

from lessons.common.llm import (
    INVALID_ARGUMENTS_KEY,
    AnthropicLLM,
    LocalLLM,
    Message,
    OpenAICompatibleLLM,
    ToolCall,
    ToolSpec,
    get_llm,
    parse_tool_call_tags,
    split_thinking,
)

WEATHER = ToolSpec(
    "get_weather",
    "Get the current weather for a city.",
    {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
)

# ------------------------------------------------------------------ text-level parsing


def test_parse_tool_call_tags():
    text = 'Let me check.\n<tool_call>\n{"name": "get_weather", "arguments": {"city": "Paris"}}\n</tool_call>'
    rest, calls = parse_tool_call_tags(text)
    assert rest == "Let me check."
    assert calls == (ToolCall("call_1", "get_weather", {"city": "Paris"}),)


def test_parse_tool_call_tags_handles_several_and_broken_json():
    text = (
        '<tool_call>{"name": "a", "arguments": {}}</tool_call>'
        "<tool_call>{name: b}</tool_call>"
        '<tool_call>{"name": "c", "arguments": [1]}</tool_call>'
    )
    rest, calls = parse_tool_call_tags(text)
    assert rest == ""
    assert [call.id for call in calls] == ["call_1", "call_2", "call_3"]
    assert calls[0] == ToolCall("call_1", "a", {})
    assert calls[1].name == ""
    assert calls[1].arguments == {INVALID_ARGUMENTS_KEY: "{name: b}"}
    assert INVALID_ARGUMENTS_KEY in calls[2].arguments
    assert parse_tool_call_tags("No tools here.") == ("No tools here.", ())


def test_split_thinking():
    assert split_thinking("<think>\n2+2 is 4\n</think>\n\nFour.") == ("2+2 is 4", "Four.")
    assert split_thinking("Four.") == ("", "Four.")
    assert split_thinking("<think>Let me see, 2+2") == ("Let me see, 2+2", "")


def test_backends_default_models(monkeypatch):
    for name in ["AIO_LOCAL_MODEL", "AIO_OPENAI_MODEL", "AIO_ANTHROPIC_MODEL"]:
        monkeypatch.delenv(name, raising=False)
    assert get_llm("local").model == "Qwen/Qwen3-0.6B"
    assert get_llm("openai").model == "qwen3:1.7b"
    assert get_llm("anthropic").model == "claude-opus-5-6"
    monkeypatch.setenv("AIO_LOCAL_MODEL", "Qwen/Qwen3-1.7B")
    assert get_llm("local").model == "Qwen/Qwen3-1.7B"
    assert get_llm("local", model="x/y").model == "x/y"


# ----------------------------------------------------------------------------- local


def test_local_template_messages():
    history = [
        Message.user("Weather in Paris?"),
        Message.assistant(tool_calls=[ToolCall("call_1", "get_weather", {"city": "Paris"})]),
        Message.tool("call_1", '{"temp_c": 7}'),
    ]
    assert LocalLLM.to_template_messages(history) == [
        {"role": "user", "content": "Weather in Paris?"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "type": "function",
                    "function": {"name": "get_weather", "arguments": {"city": "Paris"}},
                }
            ],
        },
        {"role": "tool", "content": '{"temp_c": 7}'},
    ]


@pytest.mark.slow
def test_local_llm_calls_a_tool_with_real_weights():
    llm = LocalLLM("Qwen/Qwen3-0.6B")
    try:
        llm._load()
    except OSError:
        pytest.skip(
            "Qwen/Qwen3-0.6B is not in the Hugging Face cache; run a demo once to fetch it."
        )
    history = [Message.user("What is the weather in Paris right now?")]
    first = llm.chat(history, tools=[WEATHER], max_tokens=80)
    assert first.stop_reason == "tool_use"
    assert first.tool_calls[0].name == "get_weather"
    assert first.tool_calls[0].arguments == {"city": "Paris"}
    assert "<tools>" in llm.last_prompt
    history += [first.message, Message.tool("call_1", '{"temp_c": 7, "sky": "light rain"}')]
    second = llm.chat(history, tools=[WEATHER], max_tokens=80)
    assert second.stop_reason == "end"
    assert "rain" in second.text.lower()
    assert llm.count_tokens(history, [WEATHER]) == second.usage.input_tokens
    cut = llm.chat([Message.user("Write a long poem about the sea.")], max_tokens=8)
    assert cut.stop_reason == "max_tokens"
    assert cut.usage.output_tokens == 8


# ---------------------------------------------------------------- OpenAI-compatible


@pytest.fixture
def chat_server():
    """A chat-completions server on localhost that replays queued replies and keeps requests."""
    state = SimpleNamespace(requests=[], replies=[])

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state.requests.append({"path": self.path, "body": body})
            choice = state.replies.pop(0)
            payload = {
                "id": "chatcmpl-1",
                "object": "chat.completion",
                "created": 0,
                "model": body["model"],
                "choices": [{"index": 0, **choice}],
                "usage": {"prompt_tokens": 21, "completion_tokens": 9, "total_tokens": 30},
            }
            data = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state.base_url = f"http://127.0.0.1:{server.server_port}/v1"
    yield state
    server.shutdown()
    server.server_close()


def test_openai_compatible_tool_round_trip(chat_server):
    chat_server.replies += [
        {
            "finish_reason": "tool_calls",
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_abc",
                        "type": "function",
                        "function": {"name": "get_weather", "arguments": '{"city": "Paris"}'},
                    }
                ],
            },
        },
        {
            "finish_reason": "stop",
            "message": {"role": "assistant", "content": "<think>ok</think>\n\nLight rain, 7 °C."},
        },
    ]
    llm = OpenAICompatibleLLM("test-model", base_url=chat_server.base_url)
    history = [Message.system("Be brief."), Message.user("Weather in Paris?")]

    first = llm.chat(history, tools=[WEATHER], max_tokens=64, stop=["\n\n\n"], seed=3)
    assert first.stop_reason == "tool_use"
    assert first.tool_calls == (ToolCall("call_abc", "get_weather", {"city": "Paris"}),)
    assert (first.usage.input_tokens, first.usage.output_tokens) == (21, 9)

    history += [first.message, Message.tool("call_abc", '{"temp_c": 7}')]
    second = llm.chat(history, tools=[WEATHER])
    assert second.stop_reason == "end"
    assert second.text == "Light rain, 7 °C."
    assert second.model == "test-model"

    sent = chat_server.requests[0]
    assert sent["path"] == "/v1/chat/completions"
    assert sent["body"]["tools"][0]["function"]["name"] == "get_weather"
    assert sent["body"]["tools"][0]["function"]["parameters"] == WEATHER.parameters
    assert (sent["body"]["max_tokens"], sent["body"]["temperature"]) == (64, 0.0)
    assert (sent["body"]["stop"], sent["body"]["seed"]) == (["\n\n\n"], 3)
    replayed = chat_server.requests[1]["body"]["messages"]
    assert [m["role"] for m in replayed] == ["system", "user", "assistant", "tool"]
    # On the wire, arguments are a JSON string and the result names the call it answers.
    assert replayed[2]["tool_calls"][0]["function"]["arguments"] == '{"city": "Paris"}'
    assert replayed[3] == {"role": "tool", "content": '{"temp_c": 7}', "tool_call_id": "call_abc"}
    assert "tools" not in OpenAICompatibleLLM.to_wire_messages(history)[0]


def test_openai_compatible_edge_cases(chat_server):
    chat_server.replies += [
        {
            "finish_reason": "tool_calls",
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "c1",
                        "type": "function",
                        "function": {"name": "get_weather", "arguments": "{city: Paris"},
                    }
                ],
            },
        },
        {
            "finish_reason": "stop",
            "message": {
                "role": "assistant",
                "content": '<tool_call>{"name": "get_weather", "arguments": {"city": "Rome"}}</tool_call>',
            },
        },
        {"finish_reason": "length", "message": {"role": "assistant", "content": "Once upon"}},
    ]
    llm = OpenAICompatibleLLM("m", base_url=chat_server.base_url)
    ask = [Message.user("Weather?")]
    broken = llm.chat(ask, tools=[WEATHER])
    assert broken.tool_calls[0].arguments == {INVALID_ARGUMENTS_KEY: "{city: Paris"}
    raw_tags = llm.chat(ask, tools=[WEATHER])
    assert raw_tags.stop_reason == "tool_use"
    assert raw_tags.tool_calls[0].arguments == {"city": "Rome"}
    assert llm.chat(ask).stop_reason == "max_tokens"
    assert "tools" not in chat_server.requests[2]["body"]


# ------------------------------------------------------------------------- Anthropic


class FakeAnthropic:
    """Stands in for ``anthropic.Anthropic``: records requests, replays queued responses."""

    def __init__(self, responses):
        self.requests = []
        self._responses = list(responses)
        self.messages = SimpleNamespace(create=self._create("messages"))
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create("beta")))

    def _create(self, endpoint):
        def create(**request):
            self.requests.append(
                {"endpoint": endpoint, **json.loads(json.dumps(request, default=vars))}
            )
            return self._responses.pop(0)

        return create


def claude_response(*blocks, stop_reason="end_turn", model="claude-opus-5-6"):
    usage = SimpleNamespace(
        input_tokens=10, output_tokens=5, cache_read_input_tokens=90, cache_creation_input_tokens=0
    )
    return SimpleNamespace(content=list(blocks), stop_reason=stop_reason, usage=usage, model=model)


def thinking_block():
    return SimpleNamespace(type="thinking", thinking="", signature="sig-1")


def text_block(text):
    return SimpleNamespace(type="text", text=text)


def tool_use_block(id, name, input):
    return SimpleNamespace(type="tool_use", id=id, name=name, input=input)


def test_anthropic_tool_round_trip():
    client = FakeAnthropic(
        [
            claude_response(
                thinking_block(),
                text_block("Checking both."),
                tool_use_block("toolu_1", "get_weather", {"city": "Paris"}),
                tool_use_block("toolu_2", "get_weather", {"city": "Rome"}),
                stop_reason="tool_use",
            ),
            claude_response(thinking_block(), text_block("Paris 7 °C, Rome 14 °C.")),
        ]
    )
    llm = AnthropicLLM(client=client)
    history = [
        Message.system("Be brief."),
        Message.system("Use Celsius."),
        Message.user("Weather in Paris and Rome?"),
    ]
    first = llm.chat(history, tools=[WEATHER], max_tokens=256, temperature=0.7, stop=["END"])
    assert first.stop_reason == "tool_use"
    assert first.text == "Checking both."
    assert [call.arguments["city"] for call in first.tool_calls] == ["Paris", "Rome"]
    assert first.usage.input_tokens == 100  # cached tokens are still input tokens

    history += [first.message, Message.tool("toolu_1", "7"), Message.tool("toolu_2", "14")]
    second = llm.chat(history, tools=[WEATHER])
    assert second.stop_reason == "end"
    assert second.text == "Paris 7 °C, Rome 14 °C."

    request = client.requests[0]
    assert request["endpoint"] == "beta"  # server-side refusal fallback is on for this model
    assert request["betas"] == ["server-side-fallback-2026-07-01"]
    assert request["fallbacks"] == "default"
    assert request["system"] == "Be brief.\n\nUse Celsius."
    assert request["messages"] == [{"role": "user", "content": "Weather in Paris and Rome?"}]
    assert request["tools"] == [
        {
            "name": "get_weather",
            "description": WEATHER.description,
            "input_schema": WEATHER.parameters,
        }
    ]
    assert request["output_config"] == {"effort": "medium"}
    assert request["stop_sequences"] == ["END"]
    assert "temperature" not in request  # current Claude models reject sampling parameters

    assistant, results = client.requests[1]["messages"][1:]
    # The reply is replayed exactly as it arrived, thinking block included...
    assert [block["type"] for block in assistant["content"]] == [
        "thinking",
        "text",
        "tool_use",
        "tool_use",
    ]
    assert assistant["content"][0]["signature"] == "sig-1"
    # ...and both tool results travel together in one user message.
    assert results == {
        "role": "user",
        "content": [
            {"type": "tool_result", "tool_use_id": "toolu_1", "content": "7"},
            {"type": "tool_result", "tool_use_id": "toolu_2", "content": "14"},
        ],
    }


def test_anthropic_wire_format_without_a_cached_reply():
    llm = AnthropicLLM("claude-haiku-4-5", effort=None, client=FakeAnthropic([]))
    assert llm.fallbacks is False
    system, wire = llm.to_wire(
        [
            Message.user("Add 2 and 3."),
            Message.assistant("Adding.", [ToolCall("t1", "add", {"a": 2, "b": 3})]),
            Message.tool("t1", "5"),
            Message.system("Answer in French."),
        ]
    )
    assert system == ""
    assert wire[1] == {
        "role": "assistant",
        "content": [
            {"type": "text", "text": "Adding."},
            {"type": "tool_use", "id": "t1", "name": "add", "input": {"a": 2, "b": 3}},
        ],
    }
    assert wire[3] == {"role": "system", "content": "Answer in French."}


def test_anthropic_stop_reasons():
    client = FakeAnthropic(
        [
            claude_response(stop_reason="refusal"),
            claude_response(
                text_block("I will"),
                tool_use_block("toolu_9", "get_weather", {}),
                stop_reason="max_tokens",
            ),
        ]
    )
    llm = AnthropicLLM("claude-haiku-4-5", effort=None, client=client)
    refused = llm.chat([Message.user("…")])
    assert (refused.stop_reason, refused.text, refused.tool_calls) == ("refusal", "", ())
    cut_off = llm.chat([Message.user("Weather?")], tools=[WEATHER])
    # A call cut off by the token limit may be incomplete, so it is not offered for running.
    assert (cut_off.stop_reason, cut_off.tool_calls) == ("max_tokens", ())
    assert client.requests[0]["endpoint"] == "messages"
    assert "output_config" not in client.requests[0]
    assert "fallbacks" not in client.requests[0]
