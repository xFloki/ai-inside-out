"""Replay what the real model wrote, so the lesson runs the same everywhere and offline.

``record.py`` sends every prompt of this lesson once to Gemma 4 E4B (Q4_K_M, llama.cpp, 4 CPU
cores) and saves each reply with its token counts and its time in ``recordings/gemma4_e4b.json``.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lessons.common import recorded
from lessons.common.llm import Completion, Message, Usage
from lessons.common.recorded import NotRecordedError

__all__ = ["NotRecordedError", "RecordedLLM"]


class RecordedLLM(recorded.RecordedLLM):
    recording = Path(__file__).parent / "recordings" / "gemma4_e4b.json"
    how_to_record = (
        "uv run python -m lessons.m07_rag.l10_graph_rag.record (its docstring says which server)"
    )

    def entry(
        self, messages: Sequence[Message], reply: Completion, seconds: float
    ) -> dict[str, Any]:
        return {
            "prompt_end": messages[-1].content[-120:],
            "reply": reply.text.strip(),
            "input_tokens": reply.usage.input_tokens,
            "output_tokens": reply.usage.output_tokens,
            "seconds": round(seconds, 1),
        }

    def completion(self, entry: dict[str, Any]) -> Completion:
        usage = Usage(entry["input_tokens"], entry["output_tokens"])
        return Completion(Message.assistant(entry["reply"]), usage=usage, model=self.model)
