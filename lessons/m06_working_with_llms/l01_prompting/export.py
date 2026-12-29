"""Export the data that the "Prompting" page shows.

    uv run python -m lessons.m06_working_with_llms.l01_prompting.export

Writes to web/public/data/m06_working_with_llms/l01_prompting/:

* ``grid.json``: the 32 prompts (every on/off combination of the five parts), and for
  each one the recorded answer of Qwen3-1.7B to all 40 messages, its verdict, and the
  model's five most likely first tokens;
* ``label_order.json``: what the model answers when the instruction lists the four
  queue names in each of their four rotations.

The answers are read from ``recorded/qwen3_1_7b.json`` (see ``record.py``), so this
script needs no model. Running it twice gives identical files.
"""

from __future__ import annotations

from collections import Counter

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m06_working_with_llms.l01_prompting.experiment import (
    load_recorded,
    mentioned_label,
    parse_label,
    score,
)
from lessons.m06_working_with_llms.l01_prompting.prompts import (
    DEFINITIONS,
    FORMAT,
    INSTRUCTION,
    ROLE,
    PromptParts,
    all_variants,
    build_messages,
)
from lessons.m06_working_with_llms.l01_prompting.tickets import EXAMPLES, LABELS, TICKETS

LESSON = "m06_working_with_llms/l01_prompting"
SEED = 0

PARTS = [
    {"id": "role", "label": "Role", "text": ROLE},
    {"id": "instruction", "label": "Instruction", "text": INSTRUCTION},
    {"id": "definitions", "label": "Definitions", "text": DEFINITIONS},
    {"id": "examples", "label": "Examples", "text": ""},  # built from `examples` below
    {"id": "format", "label": "Format rule", "text": FORMAT},
]


def verdict(output: str, label: str) -> str:
    """``correct``, ``wrong`` (a usable answer, the wrong queue) or ``unusable``."""
    parsed = parse_label(output)
    if parsed is None:
        return "unusable"
    return "correct" if parsed == label else "wrong"


def variant(parts: PromptParts, rows: list[dict]) -> dict:
    s = score([row["output"] for row in rows])
    return {
        "usable": s.usable,
        "correct": s.correct,
        "mentions": s.mentions,
        "prompt_tokens": round(sum(row["prompt_tokens"] for row in rows) / len(rows)),
        "rows": [
            {
                "output": row["output"],
                "truncated": row["truncated"],
                "verdict": verdict(row["output"], ticket.label),
                "mentioned": mentioned_label(row["output"]),
                "first_tokens": row["first_tokens"],
            }
            for row, ticket in zip(rows, TICKETS, strict=True)
        ],
        # The exact prompt for the first message, so the browser's prompt builder can
        # be tested against this one.
        "prompt": [m.to_dict() for m in build_messages(parts, TICKETS[0].text)],
    }


def build_grid() -> dict:
    recorded = load_recorded()
    return {
        "model": recorded["model"],
        "max_tokens": recorded["max_tokens"],
        "labels": LABELS,
        "parts": PARTS,
        "tickets": [{"text": t.text, "label": t.label} for t in TICKETS],
        "examples": [{"text": e.text, "label": e.label} for e in EXAMPLES],
        "variants": {
            parts.key: variant(parts, recorded["variants"][parts.key]["rows"])
            for parts in all_variants()
        },
    }


def build_label_order() -> dict:
    recorded = load_recorded()
    orders = []
    for key, run in recorded["label_order"].items():
        outputs = [row["output"] for row in run["rows"]]
        answers = Counter(parse_label(out) or "other" for out in outputs)
        orders.append(
            {
                "order": key.split(","),
                "answers": {name: answers.get(name, 0) for name in (*LABELS, "other")},
                "correct": score(outputs).correct,
            }
        )
    return {"model": recorded["model"], "total": len(TICKETS), "orders": orders}


def main() -> None:
    seed_everything(SEED)
    write_json(LESSON, "grid", build_grid(), seed=SEED)
    write_json(LESSON, "label_order", build_label_order(), seed=SEED)
    print(f"Wrote 2 files for {LESSON}")


if __name__ == "__main__":
    main()
