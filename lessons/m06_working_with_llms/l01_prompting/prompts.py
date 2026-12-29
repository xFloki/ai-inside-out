"""Build a prompt from parts you can switch on and off.

A prompt is text. This file keeps each kind of text in its own constant, so an
experiment can add or remove one part and measure what that part does:

    role          who the model is asked to be (the system prompt)
    instruction   what to do
    definitions   what each queue means (context the model cannot guess)
    examples      a few solved cases (few-shot prompting)
    format        what the answer must look like

Run the demo from the repository root to print the smallest and the largest prompt:

    uv run python -m lessons.m06_working_with_llms.l01_prompting.prompts
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from itertools import product

from lessons.common.llm import Message
from lessons.m06_working_with_llms.l01_prompting.tickets import EXAMPLES, TICKETS, Ticket

# region: role
ROLE = "You are a support triage assistant for an online store."
# endregion

# region: instruction
QUEUES = ("billing", "shipping", "technical", "account")


def instruction(queues: tuple[str, ...] = QUEUES) -> str:
    """The task in one sentence. ``queues`` sets the order the names are listed in."""
    names = ", ".join(queues[:-1]) + " or " + queues[-1]
    return f"Decide which support queue should handle the customer message: {names}."


# endregion

INSTRUCTION = instruction()

# region: definitions
DEFINITIONS = """\
- billing: charges, refunds, invoices, prices, payment methods
- shipping: delivery, tracking, parcels that are late, damaged or wrong
- technical: the website, the app or a product not working
- account: sign-in, passwords, profile and personal data"""
# endregion

# region: format
FORMAT = "Answer with one word: the queue name in lowercase. No punctuation, no explanation."
# endregion


@dataclass(frozen=True)
class PromptParts:
    """Which parts a prompt contains. ``PromptParts()`` is the bare message."""

    role: bool = False
    instruction: bool = False
    definitions: bool = False
    examples: bool = False
    format: bool = False

    @property
    def key(self) -> str:
        """Short id such as ``"instruction+format"``; ``"bare"`` when every part is off."""
        on = [f.name for f in fields(self) if getattr(self, f.name)]
        return "+".join(on) or "bare"


# region: build
def build_messages(
    parts: PromptParts,
    text: str,
    *,
    examples: tuple[Ticket, ...] = EXAMPLES,
    queues: tuple[str, ...] = QUEUES,
) -> list[Message]:
    """Assemble the conversation the model will see for one customer message."""
    blocks = []
    if parts.instruction:
        blocks.append(instruction(queues))
    if parts.definitions:
        blocks.append(DEFINITIONS)
    if parts.format:
        blocks.append(FORMAT)
    if parts.examples:
        blocks.extend(f"Message: {ex.text}\nQueue: {ex.label}" for ex in examples)

    # Alone, the message needs no label. Next to other parts it gets one, so the
    # model can tell instructions from data.
    blocks.append(f"Message: {text}\nQueue:" if parts.examples else f"Message: {text}")
    user = "\n\n".join(blocks) if len(blocks) > 1 else text

    messages = [Message.system(ROLE)] if parts.role else []
    messages.append(Message.user(user))
    return messages


# endregion


def all_variants() -> list[PromptParts]:
    """Every on/off combination of the five parts: 32 prompts, from bare to full."""
    names = [f.name for f in fields(PromptParts)]
    return [
        PromptParts(**dict(zip(names, bits, strict=True)))
        for bits in product([False, True], repeat=len(names))
    ]


def render(messages: list[Message]) -> str:
    """The conversation as readable text, for printing."""
    return "\n".join(f"[{m.role}]\n{m.content}\n" for m in messages)


def main() -> None:
    text = TICKETS[0].text
    for parts in (PromptParts(), PromptParts(True, True, True, True, True)):
        print(f"--- {parts.key} ---")
        print(render(build_messages(parts, text)))


if __name__ == "__main__":
    main()
