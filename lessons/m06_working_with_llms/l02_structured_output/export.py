"""Export the data that the "Structured output" page shows.

    uv run python -m lessons.m06_working_with_llms.l02_structured_output.export

Writes three files to web/public/data/m06_working_with_llms/l02_structured_output/:

- ``decoding.json``: four messages decoded under the grammar, one entry per token
- ``results.json``: how many of the 24 answers parse, fit the schema and are right
- ``toy.json``: the 12-token toy model, every logit, for the small example

The real-model files are cut from ``recorded/qwen3_1_7b.json`` (see ``record.py``), so
this runs in a second and gives identical files every time.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.m06_working_with_llms.l02_structured_output.constrain import (
    TOY_SCHEMA,
    TOY_VOCAB,
    ToyModel,
    constrained_decode,
)
from lessons.m06_working_with_llms.l02_structured_output.extract import count, grade, load_recorded
from lessons.m06_working_with_llms.l02_structured_output.grammar import (
    TICKET_SCHEMA,
    allowed_characters,
    compile_schema,
)
from lessons.m06_working_with_llms.l02_structured_output.tickets import TICKETS

LESSON = "m06_working_with_llms/l02_structured_output"

#: Which recorded decodings the scene can play: (id, run, message index).
SCENES = (("country", "told", 3), ("charged", "told", 0), ("untold", "not_told", 0))


def describe(step: dict) -> dict:
    """One token of a recorded run as the scene draws it: the model's five favorites,
    plus the token that was picked when it is not among them."""
    after = {o["token"]: o["p"] for o in step["offered"]}
    rows = [
        {"token": w["token"], "p": w["p"], "ok": w["ok"], "after": after.get(w["token"], 0.0)}
        for w in step["wanted"][:5]
    ]
    picked = step["picked"]
    if picked not in [row["token"] for row in rows]:
        rows.append({"token": picked, "p": step["picked_p"], "ok": True, "after": after[picked]})
    return {
        "place": step["state"],
        "next_chars": step["next_chars"],
        "allowed": step["allowed"],
        "kept": round(step["kept_mass"], 4),
        "picked": picked,
        "rank": step["picked_rank"],
        "rows": rows,
    }


def build_decoding() -> dict:
    recorded = load_recorded()
    scenes = []
    for scene_id, run, index in SCENES:
        row = recorded["runs"][run][index]
        steps = [describe(step) for step in row["constrained"]["steps"]]
        scenes.append(
            {
                "id": scene_id,
                "told": run == "told",
                "message": row["message"],
                "free": row["free"]["text"],
                "free_grade": grade(row["free"]["text"], TICKETS[index]),
                "constrained": row["constrained"]["text"],
                "steps": steps,
            }
        )
    return {
        "model": recorded["model"],
        "text_tokens": recorded["text_tokens"],
        "states": recorded["states"],
        "schema": TICKET_SCHEMA,
        "scenes": scenes,
    }


def build_results() -> dict:
    recorded = load_recorded()
    return {
        "total": len(TICKETS),
        "runs": {
            run: {mode: count(rows, mode) for mode in ("free", "constrained")}
            for run, rows in recorded["runs"].items()
        },
        "rows": [
            {
                "message": ticket.text,
                "truth": {
                    "queue": ticket.queue,
                    "urgent": ticket.urgent,
                    "order_id": ticket.order_id,
                },
                "answers": {
                    run: {mode: rows[i][mode]["text"] for mode in ("free", "constrained")}
                    for run, rows in recorded["runs"].items()
                },
            }
            for i, ticket in enumerate(TICKETS)
        ],
    }


def build_toy() -> dict:
    model, machine = ToyModel(), compile_schema(TOY_SCHEMA)
    steps = []
    token_ids: list[int] = []
    for step in constrained_decode(model, machine, []):
        logits = model.logits(token_ids)  # (12,)
        steps.append(
            {
                "logits": logits.tolist(),
                "allowed": np.flatnonzero(step.mask).tolist(),
                "next_chars": allowed_characters(machine, step.state),
                "picked": step.token_id,
            }
        )
        token_ids.append(step.token_id)
    return {"vocab": list(TOY_VOCAB), "steps": steps}


def main() -> None:
    write_json(LESSON, "decoding", build_decoding(), seed=0)
    write_json(LESSON, "results", build_results(), seed=0)
    write_json(LESSON, "toy", build_toy(), seed=0)
    print(f"Wrote 3 files for {LESSON}")


if __name__ == "__main__":
    main()
