"""Real token counts and real summaries, saved so that everything else runs offline.

Two things in this lesson need a real model: counting tokens (a tokenizer) and
writing the summaries that compaction puts in the context (a language model).
``record.py`` does both once with Qwen3-1.7B and saves the answers in
``recorded/qwen3_1_7b.json``, keyed by a hash of the text. The functions here read
them back, so the export and the tests need no model and no network.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from lessons.m06_working_with_llms.l03_context_engineering.context import Counter, Summarizer

RECORDED = Path(__file__).parent / "recorded" / "qwen3_1_7b.json"


def key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def load_recorded() -> dict:
    return json.loads(RECORDED.read_text(encoding="utf-8"))


def recorded_counter() -> Counter:
    """Token counts from the Qwen3 tokenizer, for the texts ``record.py`` has seen."""
    counts = load_recorded()["token_counts"]

    def count(text: str) -> int:
        try:
            return counts[key(text)]
        except KeyError:
            raise KeyError(
                "No recorded token count for this text. The conversation or a strategy "
                "changed: run record.py again (see its docstring)."
            ) from None

    return count


def recorded_summarizer() -> Summarizer:
    """The summaries Qwen3-1.7B wrote, looked up by the prompt that asked for them."""
    summaries = load_recorded()["summaries"]

    def summarize(prompt: str) -> str:
        try:
            return summaries[key(prompt)]
        except KeyError:
            raise KeyError(
                "No recorded summary for this prompt. The conversation or a strategy "
                "changed: run record.py again (see its docstring)."
            ) from None

    return summarize
