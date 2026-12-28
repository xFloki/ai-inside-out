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
                           OpenAI chat-completions protocol.
``AnthropicLLM``           the Claude API.

The message format is deliberately the smallest thing that can express a
tool-using conversation: a list of :class:`Message`, where an assistant message
may carry :class:`ToolCall` items and a ``tool`` message carries one result.
"""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

Role = Literal["system", "user", "assistant", "tool"]
StopReason = Literal["end", "tool_use", "max_tokens", "stop_sequence"]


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
# The three classes below are implemented by block B06 (see docs/PLAN.md, section 8).
# Their constructor signatures are part of the contract, so lesson code can already
# be written against them.


class LocalLLM(LLM):
    """A Hugging Face chat model running on your CPU through ``transformers``.

    The default model is small enough for a laptop (``Qwen/Qwen3-0.6B``, about
    1.2 GB of RAM). Set ``AIO_LOCAL_MODEL`` or pass ``model=`` to use another.
    """

    DEFAULT_MODEL = "Qwen/Qwen3-0.6B"

    def __init__(self, model: str | None = None, *, device: str = "cpu") -> None:
        self.model = model or os.environ.get("AIO_LOCAL_MODEL", self.DEFAULT_MODEL)
        self.device = device

    def chat(self, messages, *, tools=(), max_tokens=512, temperature=0.0, stop=(), seed=None):
        raise NotImplementedError("LocalLLM is implemented by block B06.")


class OpenAICompatibleLLM(LLM):
    """Any server that speaks the OpenAI chat-completions protocol.

    Works with Ollama (``http://localhost:11434/v1``), the llama.cpp server, vLLM,
    LM Studio and hosted compatible APIs. Reads ``AIO_OPENAI_BASE_URL``,
    ``AIO_OPENAI_MODEL`` and ``AIO_OPENAI_API_KEY`` when arguments are omitted.
    """

    def __init__(
        self,
        model: str | None = None,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self.model = model or os.environ.get("AIO_OPENAI_MODEL", "")
        self.base_url = base_url or os.environ.get(
            "AIO_OPENAI_BASE_URL", "http://localhost:11434/v1"
        )
        self.api_key = api_key or os.environ.get("AIO_OPENAI_API_KEY", "not-needed")

    def chat(self, messages, *, tools=(), max_tokens=512, temperature=0.0, stop=(), seed=None):
        raise NotImplementedError("OpenAICompatibleLLM is implemented by block B06.")


class AnthropicLLM(LLM):
    """The Claude API. Needs the ``anthropic`` package and ``ANTHROPIC_API_KEY``."""

    def __init__(self, model: str | None = None, *, api_key: str | None = None) -> None:
        self.model = model or os.environ.get("AIO_ANTHROPIC_MODEL", "")
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")

    def chat(self, messages, *, tools=(), max_tokens=512, temperature=0.0, stop=(), seed=None):
        raise NotImplementedError("AnthropicLLM is implemented by block B06.")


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
