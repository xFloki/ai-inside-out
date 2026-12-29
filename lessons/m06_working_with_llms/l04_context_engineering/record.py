"""Record token counts and summaries with a real model. About 3 minutes on 4 CPU cores.

    uv run python -m lessons.m06_working_with_llms.l04_context_engineering.record

Replays the conversation under every strategy with two real components: the
Qwen3 tokenizer counts every block, and Qwen3-1.7B (greedy decoding, thinking off)
writes the summary whenever the compaction strategy asks for one. Both are saved
in ``recorded/qwen3_1_7b.json``; ``recorded.py`` reads them back, so the export and
the tests run without a model.
"""

from __future__ import annotations

import json

from lessons.common.llm import LocalLLM
from lessons.common.seeds import seed_everything
from lessons.m06_working_with_llms.l04_context_engineering.context import (
    llm_summarizer,
    replay,
    strategies,
)
from lessons.m06_working_with_llms.l04_context_engineering.recorded import RECORDED, key

MODEL = "Qwen/Qwen3-1.7B"


def main() -> None:
    from transformers import AutoTokenizer

    seed_everything(0)
    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    summarize_live = llm_summarizer(LocalLLM(MODEL))
    token_counts: dict[str, int] = {}
    summaries: dict[str, str] = {}

    def count(text: str) -> int:
        token_counts[key(text)] = len(tokenizer(text)["input_ids"])
        return token_counts[key(text)]

    def summarize(prompt: str) -> str:
        summaries[key(prompt)] = summarize_live(prompt)
        print(f"summary ({count(prompt)} tokens in):\n{summaries[key(prompt)]}\n", flush=True)
        return summaries[key(prompt)]

    for name, strategy in strategies(summarize, count).items():
        calls = replay(strategy, count=count)
        print(f"{name}: {sum(call.prompt_tokens for call in calls)} prompt tokens", flush=True)

    data = {"model": MODEL, "token_counts": token_counts, "summaries": summaries}
    RECORDED.parent.mkdir(exist_ok=True)
    RECORDED.write_text(
        json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
