"""One small interface for talking to a language model, with four backends.

Lessons about prompting, RAG, tools and agents are written against :class:`LLM`,
so the same lesson code runs on a scripted model in tests, on a small open model
on your CPU, on a local server, or on a hosted API.

    from lessons.common.llm import Message, get_llm

    llm = get_llm()                       # picks a backend from AIO_LLM, default "scripted"
    reply = llm.chat([Message.user("Name one use of embeddings.")])
    print(reply.text)

Backends
--------
``ScriptedLLM``            deterministic replies you write yourself. Every test uses it.
``LocalLLM``               a Hugging Face model on CPU (default ``Qwen/Qwen3-0.6B``,
                           override with ``AIO_LOCAL_MODEL``).
``OpenAICompatibleLLM``    Ollama, llama.cpp server or any endpoint that speaks the
                           OpenAI chat-completions protocol (default: Ollama on
                           localhost with ``qwen3:1.7b``).
``AnthropicLLM``           the Claude API (default ``claude-opus-5-6``).

Every backend returns the same :class:`Completion`, so a lesson never needs to know
which one it is talking to. Read the three real backends side by side to see what an
"LLM API" is underneath: a prompt format, a call, and a parser for the reply.

The message format is deliberately the smallest thing that can express a
tool-using conversation: a list of :class:`Message`, where an assistant message
may carry :class:`ToolCall` items and a ``tool`` message carries one result.
"""

from __future__ import annotations

import json
import os
import re
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

Role = Literal["system", "user", "assistant", "tool"]
StopReason = Literal["end", "tool_use", "max_tokens", "stop_sequence", "refusal"]


# region: messages
@dataclass(frozen=True)
class ToolCall:
    """The model asking for a tool to be run."""

    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Message:
    """One turn of a conversation.

    ``role`` is ``system``, ``user``, ``assistant`` or ``tool``. An assistant message
    may hold ``tool_calls``. A ``tool`` message answers exactly one of them and names
    it in ``tool_call_id``.
    """

    role: Role
    content: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    tool_call_id: str | None = None

    @staticmethod
    def system(content: str) -> Message:
        return Message("system", content)

    @staticmethod
    def user(content: str) -> Message:
        return Message("user", content)

    @staticmethod
    def assistant(content: str = "", tool_calls: Iterable[ToolCall] = ()) -> Message:
        return Message("assistant", content, tuple(tool_calls))

    @staticmethod
    def tool(tool_call_id: str, content: str) -> Message:
        return Message("tool", content, tool_call_id=tool_call_id)

    def to_dict(self) -> dict[str, Any]:
        """Plain-JSON form, used for exports and recorded traces."""
        out: dict[str, Any] = {"role": self.role, "content": self.content}
        if self.tool_calls:
            out["tool_calls"] = [
                {"id": call.id, "name": call.name, "arguments": call.arguments}
                for call in self.tool_calls
            ]
        if self.tool_call_id is not None:
            out["tool_call_id"] = self.tool_call_id
        return out

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Message:
        calls = tuple(
            ToolCall(call["id"], call["name"], dict(call.get("arguments", {})))
            for call in data.get("tool_calls", ())
        )
        return Message(data["role"], data.get("content", ""), calls, data.get("tool_call_id"))


@dataclass(frozen=True)
class ToolSpec:
    """A tool the model may call: a name, what it does, and a JSON Schema for its arguments."""

    name: str
    description: str
    parameters: dict[str, Any] = field(
        default_factory=lambda: {"type": "object", "properties": {}, "required": []}
    )


@dataclass(frozen=True)
class Usage:
    """Token counts for one call. Scripted and local backends report estimates."""

    input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class Completion:
    """What a model returned for one call to :meth:`LLM.chat`."""

    message: Message
    stop_reason: StopReason = "end"
    usage: Usage = field(default_factory=Usage)
    model: str = ""

    @property
    def text(self) -> str:
        return self.message.content

    @property
    def tool_calls(self) -> tuple[ToolCall, ...]:
        return self.message.tool_calls


# endregion


# region: interface
class LLM(ABC):
    """The interface every backend implements. One method does the work: :meth:`chat`."""

    #: Identifier of the underlying model, for logs and exported traces.
    model: str = "unknown"

    @abstractmethod
    def chat(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 512,
        temperature: float = 0.0,
        stop: Sequence[str] = (),
        seed: int | None = None,
    ) -> Completion:
        """Send the conversation so far and return the model's next message.

        ``temperature=0.0`` asks for the most likely continuation, which is what
        lessons use unless they are about sampling. When ``tools`` are given, the
        reply may contain ``tool_calls`` and then has ``stop_reason == "tool_use"``.
        """

    def complete(self, prompt: str, *, system: str | None = None, **options: Any) -> str:
        """Shortcut for a single user prompt. Returns only the text of the reply."""
        messages = [Message.system(system)] if system else []
        messages.append(Message.user(prompt))
        return self.chat(messages, **options).text


# endregion


# --------------------------------------------------------------------------- scripted

ScriptedReply = (
    str | Message | Completion | Callable[[Sequence[Message]], "str | Message | Completion"]
)


class ScriptExhaustedError(RuntimeError):
    """A ``ScriptedLLM`` was called more times than it has replies."""


@dataclass(frozen=True)
class RecordedCall:
    """One call received by a :class:`ScriptedLLM`, kept for assertions in tests."""

    messages: tuple[Message, ...]
    tools: tuple[ToolSpec, ...]
    options: dict[str, Any]


def estimate_tokens(text: str) -> int:
    """Rough token count (about four characters per token in English). For estimates only."""
    return max(1, round(len(text) / 4)) if text else 0


class ScriptedLLM(LLM):
    """A model that says exactly what you tell it to. Deterministic, instant, offline.

    Give it a list of replies and it returns them in order, one per call:

        llm = ScriptedLLM(["Paris.", "About 2.1 million people."])

    A reply can be a string, a full :class:`Message` (to script tool calls), a
    :class:`Completion`, or a function that receives the messages and returns one
    of those, for replies that depend on the conversation:

        llm = ScriptedLLM([
            Message.assistant(tool_calls=[ToolCall("call_1", "search", {"query": "capital of France"})]),
            lambda messages: f"The tool said: {messages[-1].content}",
        ])

    Instead of a list, ``rules`` maps a piece of text to a reply; the first rule
    whose text appears in the last message wins, and ``default`` answers the rest:

        llm = ScriptedLLM(rules={"capital of France": "Paris."}, default="I don't know.")

    Every call is recorded in ``llm.calls`` so a test can check what the model was sent.
    """

    model = "scripted"

    def __init__(
        self,
        replies: Sequence[ScriptedReply] = (),
        *,
        rules: dict[str, ScriptedReply] | None = None,
        default: ScriptedReply | None = None,
        loop: bool = False,
    ) -> None:
        self._replies = list(replies)
        self._rules = dict(rules or {})
        self._default = default
        self._loop = loop
        self._next = 0
        self.calls: list[RecordedCall] = []

    def chat(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 512,
        temperature: float = 0.0,
        stop: Sequence[str] = (),
        seed: int | None = None,
    ) -> Completion:
        options = {
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stop": tuple(stop),
            "seed": seed,
        }
        self.calls.append(RecordedCall(tuple(messages), tuple(tools), options))

        reply = self._pick(messages)
        if callable(reply):
            reply = reply(messages)
        if isinstance(reply, Completion):
            return reply
        message = Message.assistant(reply) if isinstance(reply, str) else reply
        if message.role != "assistant":
            raise ValueError(
                f"A scripted reply must be an assistant message, got role {message.role!r}."
            )

        known = {tool.name for tool in tools}
        for call in message.tool_calls:
            if call.name not in known:
                raise ValueError(
                    f"The script calls tool {call.name!r}, but this chat() call offered {sorted(known)}. "
                    "Pass the tool in `tools=` or fix the script."
                )
        usage = Usage(
            input_tokens=sum(estimate_tokens(m.content) for m in messages),
            output_tokens=estimate_tokens(message.content)
            + sum(estimate_tokens(json.dumps(call.arguments)) for call in message.tool_calls),
        )
        stop_reason: StopReason = "tool_use" if message.tool_calls else "end"
        return Completion(message, stop_reason, usage, self.model)

    def _pick(self, messages: Sequence[Message]) -> ScriptedReply:
        last = messages[-1].content if messages else ""
        for needle, reply in self._rules.items():
            if needle in last:
                return reply
        if self._replies:
            if self._next >= len(self._replies):
                if not self._loop:
                    raise ScriptExhaustedError(
                        f"ScriptedLLM has {len(self._replies)} replies but was called "
                        f"{self._next + 1} times. Add a reply, or pass loop=True."
                    )
                self._next = 0
            reply = self._replies[self._next]
            self._next += 1
            return reply
        if self._default is not None:
            return self._default
        raise ScriptExhaustedError(
            "ScriptedLLM has nothing to say: no rule matched the last message and there are "
            "no replies and no default."
        )


# ------------------------------------------------------------------- real backends
#
# Three ways to reach a real model. Each one does the same three jobs: translate our
# messages into what the backend expects, call it, and translate the answer back into
# a Completion. Heavy imports happen inside the classes, so importing this module
# stays instant and a missing optional package only matters if you use that backend.

#: Key under which a backend reports tool arguments that were not valid JSON. The raw
#: text is kept so the caller can show it to the model and ask for a corrected call.
INVALID_ARGUMENTS_KEY = "_invalid_json"

_THINK_BLOCK = re.compile(r"<think>(.*?)</think>\s*", re.DOTALL)
_TOOL_CALL_BLOCK = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)


def split_thinking(text: str) -> tuple[str, str]:
    """Separate ``<think>…</think>`` blocks from the answer. Returns ``(thinking, answer)``.

    Open reasoning models such as Qwen3 write their scratch work between these tags. A
    block the token limit cut off before ``</think>`` is all thinking and no answer.
    """
    thoughts = [block.strip() for block in _THINK_BLOCK.findall(text)]
    answer = _THINK_BLOCK.sub("", text)
    if "<think>" in answer:
        answer, _, unfinished = answer.partition("<think>")
        thoughts.append(unfinished.strip())
    return "\n".join(thoughts), answer.strip()


# region: parse_tool_calls
def parse_tool_call_tags(text: str) -> tuple[str, tuple[ToolCall, ...]]:
    """Find Hermes-style tool calls in generated text. Returns ``(remaining_text, calls)``.

    Many open chat models are trained to ask for a tool by writing a JSON object
    between tags, and that is all a "tool call" is at the level of tokens:

        <tool_call>
        {"name": "get_weather", "arguments": {"city": "Paris"}}
        </tool_call>
    """
    calls = []
    for index, body in enumerate(_TOOL_CALL_BLOCK.findall(text), start=1):
        try:
            payload = json.loads(body)
            name, arguments = payload["name"], payload.get("arguments", {})
            if not isinstance(name, str) or not isinstance(arguments, dict):
                raise TypeError("name must be a string and arguments an object")
        except (json.JSONDecodeError, KeyError, TypeError):
            name, arguments = "", {INVALID_ARGUMENTS_KEY: body}
        calls.append(ToolCall(f"call_{index}", name, arguments))
    return _TOOL_CALL_BLOCK.sub("", text).strip(), tuple(calls)


# endregion


def _parse_json_arguments(raw: str | None) -> dict[str, Any]:
    """Decode the JSON string an OpenAI-style API uses for tool arguments."""
    if not raw:
        return {}
    try:
        arguments = json.loads(raw)
    except json.JSONDecodeError:
        return {INVALID_ARGUMENTS_KEY: raw}
    return arguments if isinstance(arguments, dict) else {INVALID_ARGUMENTS_KEY: raw}


def _require(package: str, backend: str):
    """Import an optional package, or explain how to get it."""
    try:
        return __import__(package)
    except ImportError as error:  # pragma: no cover - depends on the environment
        raise ImportError(
            f"{backend} needs the `{package}` package. Run `uv sync` from the repository "
            f"root (it installs every dependency group), or `pip install {package}`."
        ) from error


class LocalLLM(LLM):
    """A Hugging Face chat model running on your CPU through ``transformers``.

    The default model is small enough for a laptop (``Qwen/Qwen3-0.6B``, about
    3 GB of RAM as float32). Set ``AIO_LOCAL_MODEL`` or pass ``model=`` to use another;
    ``Qwen/Qwen3-1.7B`` follows tool instructions much more reliably. The weights are
    downloaded from Hugging Face on first use and cached.

    Tool calling uses the model's own chat template: the tool list is rendered into the
    prompt, and calls come back as ``<tool_call>`` JSON blocks (the Hermes convention,
    which Qwen follows). ``thinking=True`` lets a reasoning model think before it
    answers; the thoughts are removed from the reply and kept in ``last_thinking``.
    ``last_prompt`` and ``last_output`` hold the raw text of the last call, which is the
    quickest way to see what a chat API hides.
    """

    DEFAULT_MODEL = "Qwen/Qwen3-0.6B"

    def __init__(
        self, model: str | None = None, *, device: str = "cpu", thinking: bool = False
    ) -> None:
        self.model = model or os.environ.get("AIO_LOCAL_MODEL", self.DEFAULT_MODEL)
        self.device = device
        self.thinking = thinking
        self.last_thinking = ""
        self.last_prompt = ""  # exactly what the model read on the last call
        self.last_output = ""  # exactly what it wrote, before any parsing
        self._tokenizer: Any = None
        self._network: Any = None

    def _load_tokenizer(self) -> None:
        if self._tokenizer is None:
            transformers = _require("transformers", "LocalLLM")
            self._tokenizer = transformers.AutoTokenizer.from_pretrained(self.model)

    def _load(self) -> None:
        if self._network is not None:
            return
        self._load_tokenizer()
        transformers = _require("transformers", "LocalLLM")
        network = transformers.AutoModelForCausalLM.from_pretrained(self.model)
        self._network = network.to(self.device).eval()

    def render_prompt(self, messages: Sequence[Message], tools: Sequence[ToolSpec] = ()) -> str:
        """The exact text the model reads for these messages and tools."""
        self._load_tokenizer()
        return self._tokenizer.apply_chat_template(
            self.to_template_messages(messages),
            tools=[_openai_tool(tool) for tool in tools] or None,
            add_generation_prompt=True,
            enable_thinking=self.thinking,
            tokenize=False,
        )

    def count_tokens(self, messages: Sequence[Message], tools: Sequence[ToolSpec] = ()) -> int:
        """How long that prompt is in tokens: the unit a context window is measured in.

        Only the tokenizer is needed, so this is fast and does not load the weights.
        """
        prompt = self.render_prompt(messages, tools)
        return len(self._tokenizer(prompt)["input_ids"])

    @staticmethod
    def to_template_messages(messages: Sequence[Message]) -> list[dict[str, Any]]:
        """Our messages in the shape Hugging Face chat templates expect."""
        out: list[dict[str, Any]] = []
        for message in messages:
            item: dict[str, Any] = {"role": message.role, "content": message.content}
            if message.tool_calls:
                item["tool_calls"] = [
                    {"type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                    for c in message.tool_calls
                ]
            out.append(item)
        return out

    def chat(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 512,
        temperature: float = 0.0,
        stop: Sequence[str] = (),
        seed: int | None = None,
    ) -> Completion:
        import torch

        self._load()
        # region: local_chat
        # 1. Messages and tool schemas become one long string: the prompt.
        prompt = self.render_prompt(messages, tools)
        inputs = self._tokenizer(prompt, return_tensors="pt").to(self.device)
        n_prompt = inputs["input_ids"].shape[1]

        # 2. The model continues the prompt, one token at a time.
        options: dict[str, Any] = {"max_new_tokens": max_tokens, "do_sample": temperature > 0}
        if temperature > 0:
            options["temperature"] = temperature
        if stop:
            options["stop_strings"] = list(stop)
            options["tokenizer"] = self._tokenizer
        if seed is not None:
            torch.manual_seed(seed)
        with torch.no_grad():
            output_ids = self._network.generate(**inputs, **options)[0]  # (n_prompt + n_new,)
        new_ids = output_ids[n_prompt:]
        text = self._tokenizer.decode(new_ids, skip_special_tokens=True)
        self.last_prompt, self.last_output = prompt, text

        # 3. The new text is parsed back into a message: thoughts, tool calls, answer.
        self.last_thinking, text = split_thinking(text)
        text, tool_calls = parse_tool_call_tags(text) if tools else (text, ())
        # endregion

        stop_reason: StopReason = "tool_use" if tool_calls else "end"
        ended = len(new_ids) > 0 and int(new_ids[-1]) == self._tokenizer.eos_token_id
        if not tool_calls:
            for sequence in stop:
                if sequence in text:
                    text, stop_reason = text[: text.index(sequence)], "stop_sequence"
                    break
            else:
                if len(new_ids) >= max_tokens and not ended:
                    stop_reason = "max_tokens"
        usage = Usage(input_tokens=n_prompt, output_tokens=len(new_ids))
        return Completion(Message.assistant(text, tool_calls), stop_reason, usage, self.model)


def _openai_tool(tool: ToolSpec) -> dict[str, Any]:
    """A :class:`ToolSpec` in the OpenAI function-calling format, the de facto standard."""
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters,
        },
    }


class OpenAICompatibleLLM(LLM):
    """Any server that speaks the OpenAI chat-completions protocol.

    Works with Ollama (``http://localhost:11434/v1``), the llama.cpp server, vLLM,
    LM Studio and hosted compatible APIs. Reads ``AIO_OPENAI_BASE_URL``,
    ``AIO_OPENAI_MODEL`` and ``AIO_OPENAI_API_KEY`` when arguments are omitted. The
    defaults talk to Ollama on this machine: ``ollama pull qwen3:1.7b`` and it works.

    ``client`` lets a test pass a stand-in for ``openai.OpenAI``.
    """

    DEFAULT_MODEL = "qwen3:1.7b"
    DEFAULT_BASE_URL = "http://localhost:11434/v1"

    def __init__(
        self,
        model: str | None = None,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        client: Any = None,
    ) -> None:
        self.model = model or os.environ.get("AIO_OPENAI_MODEL") or self.DEFAULT_MODEL
        self.base_url = base_url or os.environ.get("AIO_OPENAI_BASE_URL", self.DEFAULT_BASE_URL)
        self.api_key = api_key or os.environ.get("AIO_OPENAI_API_KEY", "not-needed")
        self._client = client

    @staticmethod
    def to_wire_messages(messages: Sequence[Message]) -> list[dict[str, Any]]:
        """Our messages as chat-completions JSON. Tool arguments travel as a JSON *string*."""
        out: list[dict[str, Any]] = []
        for message in messages:
            item: dict[str, Any] = {"role": message.role, "content": message.content}
            if message.tool_calls:
                item["tool_calls"] = [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                    }
                    for call in message.tool_calls
                ]
            if message.tool_call_id is not None:
                item["tool_call_id"] = message.tool_call_id
            out.append(item)
        return out

    def chat(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 512,
        temperature: float = 0.0,
        stop: Sequence[str] = (),
        seed: int | None = None,
    ) -> Completion:
        if self._client is None:
            openai = _require("openai", "OpenAICompatibleLLM")
            self._client = openai.OpenAI(base_url=self.base_url, api_key=self.api_key)

        request: dict[str, Any] = {
            "model": self.model,
            "messages": self.to_wire_messages(messages),
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if tools:
            request["tools"] = [_openai_tool(tool) for tool in tools]
        if stop:
            request["stop"] = list(stop)
        if seed is not None:
            request["seed"] = seed
        response = self._client.chat.completions.create(**request)

        choice = response.choices[0]
        _, text = split_thinking(choice.message.content or "")
        tool_calls = tuple(
            ToolCall(call.id, call.function.name, _parse_json_arguments(call.function.arguments))
            for call in (choice.message.tool_calls or ())
        )
        if tools and not tool_calls:
            # Some servers return the model's raw text instead of parsing its tool calls.
            text, tool_calls = parse_tool_call_tags(text)

        # The protocol reports "stop" both for a natural end and for a stop sequence.
        finish = {"length": "max_tokens", "tool_calls": "tool_use", "function_call": "tool_use"}
        stop_reason: StopReason = (
            "tool_use" if tool_calls else finish.get(choice.finish_reason, "end")
        )
        usage = Usage(
            input_tokens=getattr(response.usage, "prompt_tokens", 0) or 0,
            output_tokens=getattr(response.usage, "completion_tokens", 0) or 0,
        )
        return Completion(
            Message.assistant(text, tool_calls), stop_reason, usage, response.model or self.model
        )


class AnthropicLLM(LLM):
    """The Claude API, through the official ``anthropic`` SDK.

    Credentials come from the environment the way the SDK resolves them
    (``ANTHROPIC_API_KEY``, or a profile created with ``ant auth login``), or from
    ``api_key=``. The model is ``AIO_ANTHROPIC_MODEL`` or ``claude-opus-5-6``.

    Things that differ from the other backends, all handled here:

    - System messages at the start of the conversation travel in a separate ``system`` field.
    - A tool result is a ``tool_result`` block inside a *user* message, and the results
      of one assistant turn must arrive together in a single message.
    - Current Claude models always think before answering and no longer accept
      ``temperature``. ``effort`` (``low`` to ``max``) controls how much they think;
      ``temperature`` and ``seed`` are ignored.
    - The model's thinking blocks must be sent back unchanged on the next request, so
      this class remembers the raw content of every reply it returned and replays it.
    - A request the safety classifiers decline comes back with ``stop_reason == "refusal"``.
      For the models that support it, the request opts into Anthropic's server-side
      fallback, which retries on another Claude model inside the same call
      (``fallbacks=False`` turns it off).

    ``client`` lets a test pass a stand-in for ``anthropic.Anthropic``.
    """

    DEFAULT_MODEL = "claude-opus-5-6"
    FALLBACK_BETA = "server-side-fallback-2026-07-01"
    #: Models that accept the server-side ``fallbacks`` parameter (checked December 2026).
    FALLBACK_MODELS = frozenset(
        {
            "claude-fable-5-2",
            "claude-fable-5-1",
            "claude-opus-5-6",
            "claude-opus-5-5",
            "claude-opus-5",
            "claude-sonnet-5-6",
            "claude-sonnet-5-5",
        }
    )

    def __init__(
        self,
        model: str | None = None,
        *,
        api_key: str | None = None,
        effort: str | None = "medium",
        fallbacks: bool | None = None,
        client: Any = None,
    ) -> None:
        self.model = model or os.environ.get("AIO_ANTHROPIC_MODEL") or self.DEFAULT_MODEL
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self.effort = effort
        self.fallbacks = self.model in self.FALLBACK_MODELS if fallbacks is None else fallbacks
        self._client = client
        # Raw content blocks of the replies we returned, keyed by what identifies the reply.
        self._raw_content: dict[tuple[str, tuple[str, ...]], Any] = {}

    @staticmethod
    def _key(message: Message) -> tuple[str, tuple[str, ...]]:
        return message.content, tuple(call.id for call in message.tool_calls)

    def to_wire(self, messages: Sequence[Message]) -> tuple[str, list[dict[str, Any]]]:
        """Split our messages into Claude's ``system`` text and ``messages`` list."""
        leading = 0
        while leading < len(messages) and messages[leading].role == "system":
            leading += 1
        system = "\n\n".join(message.content for message in messages[:leading])

        wire: list[dict[str, Any]] = []
        for message in messages[leading:]:
            if message.role == "tool":
                block = {
                    "type": "tool_result",
                    "tool_use_id": message.tool_call_id,
                    "content": message.content,
                }
                previous = wire[-1] if wire else None
                if (
                    previous
                    and previous["role"] == "user"
                    and isinstance(previous["content"], list)
                ):
                    previous["content"].append(block)  # results of one turn share one message
                else:
                    wire.append({"role": "user", "content": [block]})
            elif message.role == "assistant":
                raw = self._raw_content.get(self._key(message))
                if raw is not None:
                    wire.append({"role": "assistant", "content": raw})
                    continue
                blocks: list[dict[str, Any]] = []
                if message.content:
                    blocks.append({"type": "text", "text": message.content})
                blocks += [
                    {"type": "tool_use", "id": c.id, "name": c.name, "input": c.arguments}
                    for c in message.tool_calls
                ]
                wire.append({"role": "assistant", "content": blocks})
            else:  # "user", or a "system" message in the middle of the conversation
                wire.append({"role": message.role, "content": message.content})
        return system, wire

    def chat(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 512,
        temperature: float = 0.0,
        stop: Sequence[str] = (),
        seed: int | None = None,
    ) -> Completion:
        if self._client is None:
            anthropic = _require("anthropic", "AnthropicLLM")
            self._client = (
                anthropic.Anthropic(api_key=self.api_key) if self.api_key else anthropic.Anthropic()
            )

        system, wire = self.to_wire(messages)
        request: dict[str, Any] = {"model": self.model, "max_tokens": max_tokens, "messages": wire}
        if system:
            request["system"] = system
        if tools:
            request["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters}
                for t in tools
            ]
        if stop:
            request["stop_sequences"] = list(stop)
        if self.effort:
            request["output_config"] = {"effort": self.effort}
        if self.fallbacks:
            response = self._client.beta.messages.create(
                betas=[self.FALLBACK_BETA], fallbacks="default", **request
            )
        else:
            response = self._client.messages.create(**request)

        # A reply is a list of typed blocks: thinking, text, tool_use. Read them by type.
        text = "".join(block.text for block in response.content if block.type == "text")
        reasons = {"end_turn": "end", "tool_use": "tool_use", "max_tokens": "max_tokens"}
        reasons |= {"stop_sequence": "stop_sequence", "refusal": "refusal"}
        stop_reason: StopReason = reasons.get(response.stop_reason, "end")
        # Tool calls are only safe to run when the model stopped *because* it wants them run.
        tool_calls = tuple(
            ToolCall(block.id, block.name, dict(block.input))
            for block in response.content
            if block.type == "tool_use" and stop_reason == "tool_use"
        )
        message = Message.assistant(text, tool_calls)
        self._raw_content[self._key(message)] = response.content

        used = response.usage
        cached = (getattr(used, "cache_read_input_tokens", 0) or 0) + (
            getattr(used, "cache_creation_input_tokens", 0) or 0
        )
        usage = Usage(input_tokens=used.input_tokens + cached, output_tokens=used.output_tokens)
        return Completion(message, stop_reason, usage, response.model)


BACKENDS: dict[str, type[LLM]] = {
    "scripted": ScriptedLLM,
    "local": LocalLLM,
    "openai": OpenAICompatibleLLM,
    "anthropic": AnthropicLLM,
}


def get_llm(backend: str | None = None, **kwargs: Any) -> LLM:
    """Build the backend named by ``backend`` or by the ``AIO_LLM`` environment variable.

    The default is ``scripted`` with an empty script, so a lesson that needs a
    real model should say so: ``get_llm("local")``. Runnable demos read
    ``AIO_LLM`` so you can switch backend without editing code:

        AIO_LLM=local uv run python -m lessons.m08_agents.l01_agent_loop.demo
    """
    name = (backend or os.environ.get("AIO_LLM", "scripted")).lower()
    if name not in BACKENDS:
        raise ValueError(f"Unknown LLM backend {name!r}. Choose one of {sorted(BACKENDS)}.")
    return BACKENDS[name](**kwargs)
