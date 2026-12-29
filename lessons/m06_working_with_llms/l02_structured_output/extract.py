"""The task: turn a customer message into a ticket that a program can read.

Holds the prompt, and the checks that decide whether an answer is usable:
does it parse as JSON, and does it have the keys and types the schema asks for.

Run the demo from the repository root. It prints the recorded results of
``record.py`` (Qwen3-1.7B with and without the grammar on 24 messages):

    uv run python -m lessons.m06_working_with_llms.l02_structured_output.extract
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lessons.common.llm import Message
from lessons.m06_working_with_llms.l02_structured_output.grammar import TICKET_SCHEMA
from lessons.m06_working_with_llms.l02_structured_output.tickets import TICKETS, Ticket

RECORDED = Path(__file__).parent / "recorded" / "qwen3_1_7b.json"

SYSTEM = "You turn customer messages into support tickets for an online store."
INSTRUCTION = """\
Write a JSON ticket for the customer message with these keys:
- "queue": "billing", "shipping", "technical" or "account"
- "urgent": true if the customer needs help today, otherwise false
- "order_id": the order number as an integer, or null if the message has none
- "summary": the problem in a few words

Answer with the JSON object only."""


def build_messages(text: str, *, describe_format: bool = True) -> list[Message]:
    """The prompt. Without ``describe_format`` the model is not told that JSON is wanted."""
    request = f"{INSTRUCTION}\n\nMessage: {text}" if describe_format else f"Message: {text}"
    return [Message.system(SYSTEM), Message.user(request)]


# region: validate
def parse(output: str) -> dict[str, Any] | None:
    """What ``json.loads`` makes of the answer, or ``None`` when it is not a JSON object."""
    try:
        value = json.loads(output)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def problems(ticket: dict[str, Any], schema: dict[str, Any] = TICKET_SCHEMA) -> list[str]:
    """Every way a parsed answer breaks the schema. An empty list means it is valid."""
    found = []
    for name, rule in schema["properties"].items():
        if name not in ticket:
            found.append(f"missing key {name!r}")
            continue
        value = ticket[name]
        if "enum" in rule:
            if value not in rule["enum"]:
                found.append(f"{name}: {value!r} is not one of the allowed values")
            continue
        kinds = rule["type"] if isinstance(rule["type"], list) else [rule["type"]]
        checks = {
            "boolean": isinstance(value, bool),
            "integer": isinstance(value, int) and not isinstance(value, bool),
            "null": value is None,
            "string": isinstance(value, str) and len(value) <= rule.get("maxLength", 10**9),
        }
        if not any(checks[kind] for kind in kinds):
            found.append(f"{name}: {value!r} is not {' or '.join(kinds)}")
    found.extend(f"unexpected key {name!r}" for name in ticket if name not in schema["properties"])
    return found


# endregion


def grade(output: str, ticket: Ticket) -> dict[str, bool]:
    """Is the answer usable (parses, fits the schema), and is each field right?"""
    parsed = parse(output)
    fields = parsed if parsed is not None else {}
    return {
        "parses": parsed is not None,
        "valid": parsed is not None and not problems(parsed),
        "queue": fields.get("queue") == ticket.queue,
        "urgent": fields.get("urgent") is ticket.urgent,
        "order_id": "order_id" in fields and fields["order_id"] == ticket.order_id,
    }


def count(rows: list[dict], mode: str) -> dict[str, int]:
    """Over all messages: how many answers pass each check. ``mode``: free or constrained."""
    grades = [grade(row[mode]["text"], t) for row, t in zip(rows, TICKETS, strict=True)]
    return {key: sum(g[key] for g in grades) for key in grades[0]}


def load_recorded() -> dict:
    return json.loads(RECORDED.read_text(encoding="utf-8"))


def main() -> None:
    recorded = load_recorded()
    print(f"Recorded run: {recorded['model']}, {len(TICKETS)} messages per row\n")
    print(f"{'prompt':<20} {'decoding':<12} parses  valid  queue  urgent  order_id")
    for run, prompt in (("told", "asks for JSON"), ("not_told", "never mentions it")):
        for mode in ("free", "constrained"):
            c = count(recorded["runs"][run], mode)
            print(
                f"{prompt:<20} {mode:<12} {c['parses']:>6} {c['valid']:>6} {c['queue']:>6}"
                f" {c['urgent']:>7} {c['order_id']:>9}"
            )
    row = recorded["runs"]["told"][3]
    print("\nOne message:", row["message"])
    print("  free:       ", row["free"]["text"].replace("\n", "\\n"))
    print("  constrained:", row["constrained"]["text"])


if __name__ == "__main__":
    main()
