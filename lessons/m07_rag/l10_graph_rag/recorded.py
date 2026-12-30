"""Replay what the real model wrote, so the lesson runs the same everywhere and offline.

``record.py`` sends every prompt of this lesson once to Gemma 4 E4B (Q4_K_M, llama.cpp, 4 CPU
cores) and saves each reply with its token counts and its time in ``recordings/gemma4_e4b.json``.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lessons.common.llm import LLM, Completion, Message, Usage

RECORDING = Path(__file__).parent / "recordings" / "gemma4_e4b.json"


class NotRecordedError(KeyError):
    """The prompt is not in the recording and there is no live model to ask."""


class RecordedLLM(LLM):
    """Answers from the file. With a ``live`` model it asks for what is missing and saves it."""

    def __init__(self, path: Path = RECORDING, live: LLM | None = None) -> None:
        self.path = path
        self.live = live
        stored = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.model = stored.get("model", getattr(live, "model", "unknown"))
        self.replies: dict[str, dict[str, Any]] = stored.get("replies", {})

    @staticmethod
    def key(messages: Sequence[Message], max_tokens: int) -> str:
        payload = json.dumps([[m.role, m.content] for m in messages] + [max_tokens])
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    def entry(self, messages: Sequence[Message], max_tokens: int) -> dict[str, Any]:
        key = self.key(messages, max_tokens)
        if key not in self.replies:
            if self.live is None:
                raise NotRecordedError(
                    "This prompt was never sent to the real model. See record.py to record it."
                )
            start = time.perf_counter()
            reply = self.live.chat(messages, max_tokens=max_tokens)
            self.replies[key] = {
                "prompt_end": messages[-1].content[-120:],
                "reply": reply.text.strip(),
                "input_tokens": reply.usage.input_tokens,
                "output_tokens": reply.usage.output_tokens,
                "seconds": round(time.perf_counter() - start, 1),
            }
            self.write()
        return self.replies[key]

    def chat(
        self, messages: Sequence[Message], *, max_tokens: int = 512, **options: Any
    ) -> Completion:
        entry = self.entry(messages, max_tokens)
        usage = Usage(entry["input_tokens"], entry["output_tokens"])
        return Completion(Message.assistant(entry["reply"]), usage=usage, model=self.model)

    def write(self) -> None:
        document = {"model": self.model, "replies": dict(sorted(self.replies.items()))}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", "utf-8")
