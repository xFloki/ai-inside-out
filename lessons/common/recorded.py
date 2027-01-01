"""Replay a real model's replies, so a lesson runs the same everywhere and offline.

A lesson that needs a real language model asks it once (its ``record.py``) and keeps every reply
in a JSON file, stored under a hash of what the model had read. ``RecordedLLM`` answers from that
file. Give it a ``live`` model and it asks that model whenever a prompt is not in the file yet,
and saves the new reply. A lesson says where its file is and how to record it again:

    class RecordedLLM(recorded.RecordedLLM):
        recording = Path(__file__).parent / "recordings" / "qwen3_1.7b.json"
        how_to_record = "uv run python -m lessons.<module>.<lesson>.record"

Changing how ``key`` is made orphans every reply that is already recorded.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lessons.common.llm import LLM, Completion, Message, ToolSpec


class NotRecordedError(KeyError):
    """The prompt is not in the recording and there is no live model to ask."""


def short_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class RecordedLLM(LLM):
    """Keeps the text of each reply. Override ``key``, ``entry`` and ``completion`` to keep more.

    The key made here ignores tools: a lesson whose model calls tools overrides it.
    """

    recording: Path
    how_to_record: str
    indent = 1  # of the JSON file

    def __init__(
        self, path: Path | None = None, live: LLM | None = None, save: bool = True
    ) -> None:
        self.path = path or self.recording
        self.live = live
        self.save = save
        stored = json.loads(self.path.read_text("utf-8")) if self.path.exists() else {}
        self.model = stored.get("model", getattr(live, "model", "unknown"))
        self.replies: dict[str, Any] = stored.get("replies", {})

    def key(self, messages: Sequence[Message], tools: Sequence[ToolSpec], max_tokens: int) -> str:
        return short_hash(json.dumps([[m.role, m.content] for m in messages] + [max_tokens]))

    def entry(self, messages: Sequence[Message], reply: Completion, seconds: float) -> Any:
        """What the file keeps of a live reply."""
        return {"prompt_end": messages[-1].content[-160:], "reply": reply.text.strip()}

    def completion(self, entry: Any) -> Completion:
        """The reply that an entry of the file stands for."""
        return Completion(Message.assistant(entry["reply"]), model=self.model)

    def chat(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 512,
        **options: Any,
    ) -> Completion:
        key = self.key(messages, tools, max_tokens)
        if key not in self.replies:
            if self.live is None:
                raise NotRecordedError(
                    "This prompt was never sent to the real model, so there is no recorded reply. "
                    f"Record it with: {self.how_to_record}"
                )
            start = time.perf_counter()
            reply = self.live.chat(messages, tools=tools, max_tokens=max_tokens, **options)
            self.replies[key] = self.entry(messages, reply, time.perf_counter() - start)
            if self.save:
                self.write()
        return self.completion(self.replies[key])

    def write(self) -> None:
        document = {"model": self.model, "replies": dict(sorted(self.replies.items()))}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(document, indent=self.indent, ensure_ascii=False)
        self.path.write_text(text + "\n", "utf-8")
