"""Export the data that the "Prompt, RAG or fine-tune" page shows.

    uv run python -m lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.export

Reads the recorded run (``recorded/qwen3_0_6b.json``) and writes ``helpdesk.json`` to
web/public/data/m15_ai_engineering/l02_prompt_rag_or_fine_tune/: the facts, every recorded reply
with its verdict, and the scores. Running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.experiment import (
    VARIANTS,
    load_recorded,
    summarize,
)
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.helpdesk import (
    CHANGES,
    FACTS,
    facts_after_change,
    is_right,
)
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.methods import (
    LONG_SYSTEM,
    SHORT_SYSTEM,
    parse_reply,
)

LESSON = "m15_ai_engineering/l02_prompt_rag_or_fine_tune"
SEED = 0


def verdict(row: dict, facts) -> dict:
    fact = {f.id: f for f in facts}[row["fact"]]
    reply = parse_reply(row["output"])
    right = is_right(reply["reply"], fact.answers)
    return {
        "fact": row["fact"],
        "wording": row["wording"],
        "retrieved": row.get("retrieved", []),
        "output": row["output"],
        "right": right,
        "wrong": not right and not reply["declines"],
        "format": reply["valid"],
        "prompt_tokens": row["prompt_tokens"],
    }


def build(record: dict | None = None) -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    record = record or load_recorded()
    changed = facts_after_change()
    parts = record["parts"]
    return {
        "summary": summarize(record),
        "systems": {"long": LONG_SYSTEM, "short": SHORT_SYSTEM},
        "facts": [
            {
                "id": f.id,
                "text": f.text,
                "question": f.question,
                "paraphrase": f.paraphrase,
                "topic": f.topic,
                "changed": CHANGES[f.id][0] if f.id in CHANGES else None,
            }
            for f in FACTS
        ],
        "replies": {m: [verdict(r, FACTS) for r in parts[m]] for m in VARIANTS},
        "changed_replies": {
            m: [verdict(r, changed) for r in parts[f"{m}_changed"]]
            for m in VARIANTS
            if f"{m}_changed" in parts
        },
    }


def main() -> None:
    path = write_json(LESSON, "helpdesk", build(), seed=SEED, digits=4)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
