"""Replay a real model's replies, so the lesson runs the same everywhere.

The system under test and the judges in this lesson call a language model. To keep the numbers on the page
reproducible, and the tests offline, every reply of the real model was recorded once
(``record.py``, Qwen3-1.7B on a CPU) into ``recordings/qwen3_1.7b.json``.
``RecordedLLM`` answers from that file. Give it a ``live`` model and it asks that model
whenever a prompt is not in the file yet, and saves the new reply.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lessons.common.llm import LLM, Completion, Message

RECORDING = Path(__file__).parent / "recordings" / "qwen3_1.7b.json"


class NotRecordedError(KeyError):
    """The prompt is not in the recording and there is no live model to ask."""


class RecordedLLM(LLM):
    def __init__(self, path: Path = RECORDING, live: LLM | None = None, save: bool = True) -> None:
        self.path = path
        self.live = live
        self.save = save
        stored = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.model = stored.get("model", getattr(live, "model", "unknown"))
        self.replies: dict[str, dict[str, str]] = stored.get("replies", {})

    @staticmethod
    def key(messages: Sequence[Message], max_tokens: int) -> str:
        payload = json.dumps([[m.role, m.content] for m in messages] + [max_tokens])
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    def chat(
        self, messages: Sequence[Message], *, max_tokens: int = 512, **options: Any
    ) -> Completion:
        key = self.key(messages, max_tokens)
        if key not in self.replies:
            if self.live is None:
                raise NotRecordedError(
                    "This prompt was never sent to the real model, so there is no recorded reply. "
                    "Record it with: AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B "
                    "uv run python -m lessons.m07_rag.l07_evaluating_rag.record"
                )
            reply = self.live.chat(messages, max_tokens=max_tokens, **options).text.strip()
            self.replies[key] = {"prompt_end": messages[-1].content[-160:], "reply": reply}
            if self.save:
                self.write()
        return Completion(Message.assistant(self.replies[key]["reply"]), model=self.model)

    def write(self) -> None:
        document = {"model": self.model, "replies": dict(sorted(self.replies.items()))}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", "utf-8")
