"""Why did the definitions help? Four control prompts that take the explanation apart.

The definitions add 24 right answers. They do two things at once: they repeat the four
names as a list, and they say what each name covers. A control keeps one of the two:

    uv run python -m lessons.m06_working_with_llms.l01_prompting.controls

prints the recorded answers of Qwen3-1.7B. ``record.py`` produced them.
"""

from __future__ import annotations

from collections import Counter

from lessons.common.llm import Message
from lessons.m06_working_with_llms.l01_prompting.experiment import load_recorded, score
from lessons.m06_working_with_llms.l01_prompting.prompts import DEFINITIONS, FORMAT, INSTRUCTION

# region: empty
EMPTY = """\
- billing: messages for the billing team
- shipping: messages for the shipping team
- technical: messages for the technical team
- account: messages for the account team"""
# endregion

ALL_BILLING = "\n\n".join(
    f"Message: {text}\nQueue: billing"
    for text in (
        "I returned the shoes two weeks ago and have not been paid back.",
        "The invoice has the wrong company name.",
        "Why was my card charged a fee?",
        "The price is not what was advertised.",
    )
)


def billing_last(lines: str) -> str:
    """The same lines, with the first one moved to the end."""
    first, *rest = lines.split("\n")
    return "\n".join([*rest, first])


#: What goes between the instruction and the message, in place of the definitions.
CONTROLS = {
    "empty lines": [EMPTY, FORMAT],
    "empty lines, billing last": [billing_last(EMPTY), FORMAT],
    "definitions, billing last": [billing_last(DEFINITIONS), FORMAT],
    "four billing examples": [FORMAT, ALL_BILLING],
}


def build_control(name: str, text: str) -> list[Message]:
    """The prompt of one control, built like the prompts in ``prompts.py``."""
    ending = "\nQueue:" if name == "four billing examples" else ""
    return [
        Message.user("\n\n".join([INSTRUCTION, *CONTROLS[name], f"Message: {text}{ending}"])),
    ]


def main() -> None:
    recorded = load_recorded()
    runs = {
        "nothing": recorded["variants"]["instruction+format"],
        "definitions": recorded["variants"]["instruction+definitions+format"],
        **recorded["controls"],
    }
    print(f"{'instruction, format and ...':<28} {'right':>5} {'billing':>8}")
    for name, run in runs.items():
        outputs = [row["output"] for row in run["rows"]]
        print(f"{name:<28} {score(outputs).correct:>5} {Counter(outputs)['billing']:>8}")


if __name__ == "__main__":
    main()
