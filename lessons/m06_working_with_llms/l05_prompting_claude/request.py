"""One request to the Claude API, with eight problems and the repair for each.

A request is more than the text of a prompt: it has settings, a system prompt and
messages. ``build_request`` assembles all of it. Every repair is a switch, so you can
see what each one changes:

    uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.request

The advice comes from Anthropic's documentation, read on 2026-12-29.
"""

from __future__ import annotations

import json
from collections.abc import Collection
from typing import Any

MODEL = "claude-opus-5-6"

QUESTION = "A bowl from my order arrived broken. Do I have to pay to send it back?"

POLICIES = {
    "returns.md": (
        "Unused items can be returned within 30 days of delivery. We pay the refund within "
        "5 working days after the parcel reaches us. Return postage costs $4.90 and comes "
        "off the refund, unless the item arrived broken."
    ),
    "shipping.md": (
        "Orders leave within 2 working days. Tracking starts when the courier scans the "
        "parcel, which can take 24 hours. If an item arrives broken, send us a photo within "
        "14 days and we send a new one for free."
    ),
}

# region: role
GENERIC_ROLE = "You are a helpful assistant."
ROLE = (
    "You answer customers of Fern & Clay, a small shop that sells pottery online. "
    "Your reply is sent as an email, exactly as you write it."
)
# endregion

# region: rules
SHOUTED_RULE = "CRITICAL: You MUST ALWAYS follow the policy. NEVER make things up!!!"
REASONED_RULE = (
    "Follow the shop's policies, because the shop has to honor whatever your reply promises. "
    "If they do not answer the question, say that a person will write back within a day."
)
# endregion

# region: format
DONT_FORMAT = "Don't use markdown. Don't write too much."
DO_FORMAT = "Write one or two short paragraphs of plain text, 80 words at most."
# endregion

# region: examples
EXAMPLES = """<examples>
<example>
<question>Can I return a plate I have not used?</question>
<reply>Yes, within 30 days of delivery. Return postage is $4.90, and it comes off your refund.</reply>
</example>
<example>
<question>Can you engrave a name on a mug?</question>
<reply>I can't tell from here, so I have passed your question on. A person will write back within a day.</reply>
</example>
<example>
<question>My parcel has not left yet. Is that normal?</question>
<reply>It is for the first 2 working days, which is how long we take to send an order. If more time has passed, reply to this email.</reply>
</example>
</examples>"""
# endregion

#: The repairs, in the order the page lists them.
FIXES = ("sampling", "prefill", "role", "reason", "positive", "tags", "last", "examples")


# region: documents
def loose_documents() -> str:
    """The policies pasted one after the other. Where does one end?"""
    return "\n".join(POLICIES.values())


def tagged_documents() -> str:
    """Each policy inside tags, with its name beside it."""
    parts = ["<documents>"]
    for index, (source, text) in enumerate(POLICIES.items(), start=1):
        parts += [
            f'<document index="{index}">',
            f"<source>{source}</source>",
            f"<document_content>{text}</document_content>",
            "</document>",
        ]
    return "\n".join([*parts, "</documents>"])


# endregion


# region: build
def build_request(question: str, fixes: Collection[str] = FIXES) -> dict[str, Any]:
    """The arguments of one ``client.messages.create`` call."""
    system = [
        ROLE if "role" in fixes else GENERIC_ROLE,
        REASONED_RULE if "reason" in fixes else SHOUTED_RULE,
        DO_FORMAT if "positive" in fixes else DONT_FORMAT,
    ]
    if "examples" in fixes:
        system.append(EXAMPLES)

    documents = tagged_documents() if "tags" in fixes else loose_documents()
    asked = f"<question>{question}</question>" if "tags" in fixes else question
    user = [documents, asked] if "last" in fixes else [asked, documents]

    request: dict[str, Any] = {"model": MODEL, "max_tokens": 2000}
    if "sampling" in fixes:
        request["output_config"] = {"effort": "low"}
    else:
        request["temperature"] = 0
    request["system"] = "\n\n".join(system)
    request["messages"] = [{"role": "user", "content": "\n\n".join(user)}]
    if "prefill" not in fixes:
        request["messages"].append({"role": "assistant", "content": "Dear customer,"})
    return request


# endregion


def show(request: dict[str, Any]) -> str:
    """The request as text a person can read."""
    settings = {k: v for k, v in request.items() if k not in ("system", "messages")}
    lines = [json.dumps(settings), "", "[system]", request["system"]]
    for message in request["messages"]:
        lines += ["", f"[{message['role']}]", message["content"]]
    return "\n".join(lines)


def main() -> None:
    print(show(build_request(QUESTION)))


if __name__ == "__main__":
    main()
