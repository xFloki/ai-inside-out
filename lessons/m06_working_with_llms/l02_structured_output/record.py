"""Record the lesson's experiment on a real model. About 30 minutes on 4 CPU cores.

    uv run python -m lessons.m06_working_with_llms.l02_structured_output.record

For each of the 24 messages, Qwen3-1.7B writes a ticket twice with greedy decoding:
once freely, and once with ``constrained_decode`` and the ticket grammar. Both are done
with the prompt that describes the JSON ("told") and with one that never mentions it
("not_told"), which shows what the grammar can do without the model's help. For the
constrained run every step is saved: the grammar state, how many tokens were
allowed, how much of the model's probability they held, the model's favorite
tokens and whether each was allowed, and the token that was picked.

The result is committed as ``recorded/qwen3_1_7b.json``; ``export.py`` turns it into
the data the page shows, so nobody needs to rerun this to build the site.
"""

from __future__ import annotations

import json
import time

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m06_working_with_llms.l02_structured_output.constrain import (
    Step,
    constrained_decode,
    free_decode,
    text_of,
)
from lessons.m06_working_with_llms.l02_structured_output.extract import (
    RECORDED,
    build_messages,
    load_recorded,
)
from lessons.m06_working_with_llms.l02_structured_output.grammar import (
    TICKET_SCHEMA,
    Machine,
    allowed_characters,
    compile_schema,
)
from lessons.m06_working_with_llms.l02_structured_output.real_model import MODEL, HFTokenModel
from lessons.m06_working_with_llms.l02_structured_output.tickets import TICKETS

TOP_K = 6
MAX_TOKENS = 96


def describe(step: Step, machine: Machine, vocab: list[str]) -> dict:
    """One decoding step as plain data."""
    wanted = np.argsort(-step.probs)[:TOP_K]
    offered = np.argsort(-step.constrained_probs)[:TOP_K]
    return {
        "state": machine.labels[step.state],
        "next_chars": allowed_characters(machine, step.state),
        "allowed": int(step.mask.sum()),
        "kept_mass": round(step.kept_mass, 6),
        "wanted": [
            {"token": vocab[i], "p": round(float(step.probs[i]), 4), "ok": bool(step.mask[i])}
            for i in wanted
        ],
        "offered": [
            {"token": vocab[i], "p": round(float(step.constrained_probs[i]), 4)}
            for i in offered
            if step.constrained_probs[i] > 0
        ],
        "picked": vocab[step.token_id],
        "picked_p": round(float(step.probs[step.token_id]), 4),
        "picked_rank": int((step.probs > step.probs[step.token_id]).sum()) + 1,
    }


def run(model: HFTokenModel, machine: Machine, text: str, *, describe_format: bool) -> dict:
    """One message, answered freely and under the grammar."""
    prompt_ids = model.encode_chat(build_messages(text, describe_format=describe_format))
    free_ids = free_decode(model, prompt_ids, stop_id=model.stop_id, max_tokens=MAX_TOKENS)
    steps = constrained_decode(model, machine, prompt_ids, max_tokens=MAX_TOKENS)
    return {
        "prompt_tokens": len(prompt_ids),
        "free": {
            "text": model.tokenizer.decode(free_ids),
            "tokens": [model.vocab[i] for i in free_ids],
        },
        "constrained": {
            "text": text_of(steps, model.vocab),
            "steps": [describe(step, machine, model.vocab) for step in steps],
        },
    }


def main() -> None:
    seed_everything(0)
    data = load_recorded() if RECORDED.exists() else {"runs": {}}
    model = HFTokenModel()
    machine = compile_schema(TICKET_SCHEMA)
    data |= {
        "model": MODEL,
        "vocab_size": len(model.vocab),
        "text_tokens": sum(text != "" for text in model.vocab),
        "states": len(machine.edges),
    }
    RECORDED.parent.mkdir(exist_ok=True)
    for name, describe_format in (("told", True), ("not_told", False)):
        rows = data["runs"].setdefault(name, [])
        for index in range(len(rows), len(TICKETS)):  # continue where an earlier run stopped
            started = time.time()
            text = TICKETS[index].text
            rows.append(
                {"message": text, **run(model, machine, text, describe_format=describe_format)}
            )
            RECORDED.write_text(
                json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            row = rows[-1]
            print(
                f"{name} {index + 1:>2}/{len(TICKETS)} {time.time() - started:4.0f} s", flush=True
            )
            print(f"  free:        {row['free']['text']!r}", flush=True)
            print(f"  constrained: {row['constrained']['text']}", flush=True)


if __name__ == "__main__":
    main()
