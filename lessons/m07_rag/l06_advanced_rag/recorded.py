"""Replay a real model's replies, so the lesson runs the same everywhere.

The patterns in this lesson call a language model. To keep the numbers on the page
reproducible, and the tests offline, every reply of the real model was recorded once
(``record.py``, Qwen3-1.7B on a CPU) into ``recordings/qwen3_1.7b.json``.
``RecordedLLM`` answers from that file (see ``lessons/common/recorded.py``).
"""

from __future__ import annotations

from pathlib import Path

from lessons.common import recorded
from lessons.common.recorded import NotRecordedError

__all__ = ["NotRecordedError", "RecordedLLM"]


class RecordedLLM(recorded.RecordedLLM):
    recording = Path(__file__).parent / "recordings" / "qwen3_1.7b.json"
    how_to_record = (
        "AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B "
        "uv run python -m lessons.m07_rag.l06_advanced_rag.record"
    )
