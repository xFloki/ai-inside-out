"""Replay a real model's replies, tool calls included, so every run here is reproducible.

``record.py`` asked Qwen3-1.7B once and stored each reply under a hash of what the model had
read. ``RecordedLLM`` answers from that file. With a ``live`` model it asks that model whenever
a conversation is new, and keeps the reply.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lessons.common.llm import LLM, Completion, Message, ToolSpec, Usage

RECORDING = Path(__file__).parent / "recordings" / "qwen3_1.7b.json"


class NotRecordedError(KeyError):
    """This conversation is not in the recording and there is no live model to ask."""


class RecordedLLM(LLM):
    def __init__(self, path: Path = RECORDING, live: LLM | None = None) -> None:
        self.path, self.live = path, live
        stored = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.model = stored.get("model", getattr(live, "model", "unknown"))
        self.replies: dict[str, dict[str, Any]] = stored.get("replies", {})

    def chat(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 512,
        **options: Any,
    ) -> Completion:
        read = [[m.to_dict() for m in messages], [vars(t) for t in tools], max_tokens]
        key = hashlib.sha256(json.dumps(read).encode()).hexdigest()[:16]
        if key not in self.replies:
            if self.live is None:
                raise NotRecordedError(
                    "This conversation was never sent to the real model. Record it with "
                    "AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B "
                    "uv run python -m lessons.m13_capstones.c02_research_agent.record"
                )
            reply = self.live.chat(messages, tools=tools, max_tokens=max_tokens, **options)
            self.replies[key] = {
                "message": reply.message.to_dict(),
                "input_tokens": reply.usage.input_tokens,
                "output_tokens": reply.usage.output_tokens,
            }
        stored = self.replies[key]
        message = Message.from_dict(stored["message"])
        stop = "tool_use" if message.tool_calls else "end"
        usage = Usage(stored["input_tokens"], stored["output_tokens"])
        return Completion(message, stop, usage, self.model)

    def write(self) -> None:
        document = {"model": self.model, "replies": dict(sorted(self.replies.items()))}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", "utf-8")
