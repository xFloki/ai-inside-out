"""The candidates, and what their model cards say. Read on Hugging Face on 2026-12-29.

All ten are open models in the same format: GGUF files with about four bits per weight
(``Q4_K_M``), the usual choice for running a model on your own machine.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

RECORDED = Path(__file__).parent / "recorded" / "runs.jsonl"


@dataclass(frozen=True)
class Candidate:
    name: str
    maker: str
    card: str  # the page on Hugging Face
    released: str
    license: str
    files: str  # where the GGUF file came from

    @property
    def id(self) -> str:
        return self.card.split("/")[1].lower()

    @property
    def file(self) -> str:
        return f"{self.card.split('/')[1]}-Q4_K_M.gguf"


APACHE = "Apache 2.0"
LFM = "LFM Open License"  # free, except for commercial use by companies with 10 M$ a year or more

CANDIDATES = (
    Candidate("LFM2.5 350M", "Liquid AI", "LiquidAI/LFM2.5-350M", "2026-03", LFM, "LiquidAI"),
    Candidate("Qwen3.5 0.8B", "Alibaba", "Qwen/Qwen3.5-0.8B", "2026-02", APACHE, "unsloth"),
    Candidate("LFM3 1.7B", "Liquid AI", "LiquidAI/LFM3-1.7B", "2026-10", LFM, "LiquidAI"),
    Candidate("Qwen3 1.7B", "Alibaba", "Qwen/Qwen3-1.7B", "2025-04", APACHE, "unsloth"),
    Candidate("Qwen3.5 2B", "Alibaba", "Qwen/Qwen3.5-2B", "2026-02", APACHE, "unsloth"),
    Candidate(
        "Granite 4.2 3B", "IBM", "ibm-granite/granite-4.2-3b", "2026-08", APACHE, "ibm-granite"
    ),
    Candidate("Qwen3.5 4B", "Alibaba", "Qwen/Qwen3.5-4B", "2026-02", APACHE, "unsloth"),
    Candidate("Gemma 4 E2B", "Google", "google/gemma-4-E2B-it", "2026-03", APACHE, "unsloth"),
    Candidate("Gemma 4 E4B", "Google", "google/gemma-4-E4B-it", "2026-03", APACHE, "unsloth"),
    Candidate("Qwen3.5 9B", "Alibaba", "Qwen/Qwen3.5-9B", "2026-02", APACHE, "unsloth"),
)
