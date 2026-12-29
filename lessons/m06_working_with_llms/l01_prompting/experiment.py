"""Run a prompt on every test message and measure what comes back.

"This prompt feels better" is not a measurement. This file turns a prompt into three
numbers over the 40 test messages:

    usable    the answer is exactly one queue name, so a program can act on it
    correct   usable, and it is the right queue
    mentions  the right queue is the first one named anywhere in the answer
              (what a patient human reader would accept)

``run`` works with any backend of ``lessons.common.llm``. The numbers on the lesson
page come from ``record.py``, which runs the same prompts on Qwen3-1.7B and also
saves the model's next-token probabilities.

Run the demo from the repository root. It prints the recorded results; with
``AIO_LLM=local`` (or ``openai``, ``anthropic``) it also runs three prompts live:

    uv run python -m lessons.m06_working_with_llms.l01_prompting.experiment
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from lessons.common.llm import LLM, get_llm
from lessons.m06_working_with_llms.l01_prompting.prompts import PromptParts, build_messages
from lessons.m06_working_with_llms.l01_prompting.tickets import LABELS, TICKETS, Ticket

RECORDED = Path(__file__).parent / "recorded" / "qwen3_1_7b.json"
MAX_TOKENS = 16  # enough for a one-word answer; a chatty answer is cut off here


# region: score
def parse_label(output: str) -> str | None:
    """The queue a program would read from the answer: the whole answer, or nothing."""
    word = output.strip()
    return word if word in LABELS else None


def mentioned_label(output: str) -> str | None:
    """The first queue name that appears anywhere in the answer, in any letter case."""
    lowered = output.lower()
    found = [(lowered.index(label), label) for label in LABELS if label in lowered]
    return min(found)[1] if found else None


@dataclass(frozen=True)
class Score:
    usable: int
    correct: int
    mentions: int
    total: int


def score(outputs: list[str], tickets: tuple[Ticket, ...] = TICKETS) -> Score:
    pairs = list(zip(outputs, tickets, strict=True))
    return Score(
        usable=sum(parse_label(out) is not None for out, _ in pairs),
        correct=sum(parse_label(out) == ticket.label for out, ticket in pairs),
        mentions=sum(mentioned_label(out) == ticket.label for out, ticket in pairs),
        total=len(pairs),
    )


# endregion


# region: run
def run(llm: LLM, parts: PromptParts, tickets: tuple[Ticket, ...] = TICKETS) -> list[str]:
    """Send every message through the prompt and return the model's answers."""
    return [
        llm.chat(build_messages(parts, ticket.text), max_tokens=MAX_TOKENS).text
        for ticket in tickets
    ]


# endregion


def load_recorded() -> dict:
    """The saved run of all 32 prompts on Qwen3-1.7B (see ``record.py``)."""
    return json.loads(RECORDED.read_text(encoding="utf-8"))


def main() -> None:
    recorded = load_recorded()
    print(f"Recorded run: {recorded['model']}, {len(TICKETS)} messages per prompt\n")
    print(f"{'prompt':<50} usable correct mentions")
    for key in (
        "bare",
        "instruction",
        "instruction+format",
        "instruction+examples+format",
        "instruction+definitions+format",
        "role+instruction+definitions+examples+format",
    ):
        s = score([row["output"] for row in recorded["variants"][key]["rows"]])
        print(f"{key:<50} {s.usable:>6} {s.correct:>7} {s.mentions:>8}")

    if os.environ.get("AIO_LLM", "scripted") == "scripted":
        print("\nSet AIO_LLM=local to run three of the prompts live on your machine.")
        return
    llm = get_llm()
    print(f"\nLive on {llm.model}, all {len(TICKETS)} messages:")
    for parts in (
        PromptParts(instruction=True, format=True),
        PromptParts(instruction=True, definitions=True, format=True),
        PromptParts(role=True, instruction=True, definitions=True, examples=True, format=True),
    ):
        replies = [llm.chat(build_messages(parts, t.text), max_tokens=MAX_TOKENS) for t in TICKETS]
        s = score([reply.text for reply in replies])
        tokens = sum(reply.usage.input_tokens for reply in replies) / len(replies)
        print(
            f"{parts.key:<50} {s.usable:>6} {s.correct:>7} {s.mentions:>8}"
            f"  {tokens:.0f} prompt tokens",
            flush=True,
        )


if __name__ == "__main__":
    main()
