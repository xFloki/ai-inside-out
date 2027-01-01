"""Replay a real model's replies, tool calls included, so every run here is reproducible.

``record.py`` asked Qwen3-1.7B once and stored each reply under a hash of what the model had
read: the whole conversation and the tools it was offered. ``RecordedLLM`` answers from that file
(see ``lessons/common/recorded.py``).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lessons.common import recorded
from lessons.common.llm import Completion, Message, ToolSpec, Usage
from lessons.common.recorded import NotRecordedError, short_hash

__all__ = ["NotRecordedError", "RecordedLLM"]


class RecordedLLM(recorded.RecordedLLM):
    recording = Path(__file__).parent / "recordings" / "qwen3_1.7b.json"
    how_to_record = (
        "AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B "
        "uv run python -m lessons.m13_capstones.c02_research_agent.record"
    )
    indent = 2

    def key(self, messages: Sequence[Message], tools: Sequence[ToolSpec], max_tokens: int) -> str:
        read = [[m.to_dict() for m in messages], [vars(t) for t in tools], max_tokens]
        return short_hash(json.dumps(read))

    def entry(
        self, messages: Sequence[Message], reply: Completion, seconds: float
    ) -> dict[str, Any]:
        return {
            "message": reply.message.to_dict(),
            "input_tokens": reply.usage.input_tokens,
            "output_tokens": reply.usage.output_tokens,
        }

    def completion(self, entry: dict[str, Any]) -> Completion:
        message = Message.from_dict(entry["message"])
        stop = "tool_use" if message.tool_calls else "end"
        usage = Usage(entry["input_tokens"], entry["output_tokens"])
        return Completion(message, stop, usage, self.model)
