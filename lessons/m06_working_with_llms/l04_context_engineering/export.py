"""Export the data that the "Context engineering" page shows.

    uv run python -m lessons.m06_working_with_llms.l04_context_engineering.export

Writes ``replay.json`` to web/public/data/m06_working_with_llms/l04_context_engineering/:
the conversation replayed under each strategy, call by call. For every call it holds
the blocks in the prompt, the tokens sent, read from the cache and written back,
what the strategy did, and which early facts are still in the context.

Token counts and summaries are read from ``recorded/qwen3_1_7b.json`` (see
``record.py``), so this script needs no model. Running it twice gives identical files.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m06_working_with_llms.l04_context_engineering.context import (
    KEEP_ROUNDS,
    RESERVE,
    WINDOW,
    Block,
    Call,
    replay,
    strategies,
)
from lessons.m06_working_with_llms.l04_context_engineering.conversation import EVENTS, FACTS
from lessons.m06_working_with_llms.l04_context_engineering.cost import (
    DEFAULT_PRICES,
    PRICE_LISTS,
    cost,
    usage_by_call,
)
from lessons.m06_working_with_llms.l04_context_engineering.recorded import (
    load_recorded,
    recorded_counter,
    recorded_summarizer,
)

LESSON = "m06_working_with_llms/l04_context_engineering"
SEED = 0
PREVIEW = 160  # characters of each block shown on hover

LABELS = {
    "keep_everything": "Keep everything",
    "sliding_window": "Sliding window",
    "clear_tool_results": "Clear tool results",
    "compact": "Compact",
}


def preview(text: str) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= PREVIEW else flat[: PREVIEW - 1] + "…"


def describe_block(block: Block) -> dict:
    full = block.kind == "summary"  # summaries are short and worth reading whole
    return {
        "kind": block.kind,
        "round": block.round,
        "tokens": block.tokens,
        "text": block.text if full else preview(block.text),
    }


def describe_calls(calls: list[Call], billed: list[Call]) -> list[dict]:
    """One entry per call. ``billed`` is the same replay with a window that never rejects."""
    usages = usage_by_call(calls)
    unlimited = usage_by_call(billed)
    out = []
    for call, usage, free in zip(calls, usages, unlimited, strict=True):
        out.append(
            {
                "event": call.event,
                "round": call.round,
                "blocks": [[block.id, block.tokens] for block in call.blocks],
                "prompt": call.prompt_tokens,
                "output": call.output_tokens,
                "fits": call.fits,
                # Tokens of the prompt found in the cache. For a rejected call this is what
                # a window without a limit would have read.
                "cached": (usage or free).cached,
                "summary": list(call.summary_call) if call.summary_call else None,
                "note": call.note,
                "facts": call.facts,
                "blind": call.blind,
            }
        )
    return out


def build() -> dict:
    count, summarize = recorded_counter(), recorded_summarizer()
    blocks: dict[str, dict] = {}
    replays = {}
    for name, strategy in strategies(summarize, count).items():
        calls = replay(strategy, count=count)
        billed = calls
        if name == "keep_everything":
            billed = replay(strategy, count=count, window=10**9)
        for call in calls:
            for block in call.blocks:
                if block.id not in blocks or block.tokens > blocks[block.id]["tokens"]:
                    blocks[block.id] = describe_block(block)  # the uncleared version wins
        described = describe_calls(calls, billed)
        usages = [u for u in usage_by_call(calls) if u is not None]
        replays[name] = {
            "label": LABELS[name],
            "calls": described,
            "totals": {
                "accepted": len(usages),
                "prompt_tokens": sum(u.prompt for u in usages),
                "cached_tokens": sum(u.cached for u in usages),
                "dollars": round(sum(cost(u, DEFAULT_PRICES, caching=False) for u in usages), 6),
                "dollars_cached": round(
                    sum(cost(u, DEFAULT_PRICES, caching=True) for u in usages), 6
                ),
                "blind_calls": sum(bool(call.blind) for call in calls),
            },
        }
    return {
        "model": load_recorded()["model"],
        "window": WINDOW,
        "reserve": RESERVE,
        "keep_rounds": KEEP_ROUNDS,
        "events": [{"kind": event.kind, "text": preview(event.text)} for event in EVENTS],
        "facts": [label for label, _ in FACTS],
        "blocks": dict(sorted(blocks.items())),
        "strategies": replays,
        "prices": {name: asdict(prices) for name, prices in PRICE_LISTS.items()},
        "prices_read_on": "2026-12-29",
    }


def main() -> None:
    seed_everything(SEED)
    path = write_json(LESSON, "replay", build(), seed=SEED)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
