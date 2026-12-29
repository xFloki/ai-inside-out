"""The prompt every candidate gets: the best one of the prompting lesson (m06 l01).

It was written on one of the candidates, Qwen3-1.7B, which gives that model a small home
advantage. ``examples`` is the same prompt with four solved messages added: a second
prompt shows how much a ranking depends on the wording.
"""

from __future__ import annotations

ROLE = "You are a support triage assistant for an online store."

# region: prompt
INSTRUCTION = """\
Decide which support queue should handle the customer message: \
billing, shipping, technical or account.

- billing: charges, refunds, invoices, prices, payment methods
- shipping: delivery, tracking, parcels that are late, damaged or wrong
- technical: the website, the app or a product not working
- account: sign-in, passwords, profile and personal data

Answer with one word: the queue name in lowercase. No punctuation, no explanation."""
# endregion

EXAMPLES = """\
Message: I returned the shoes two weeks ago and have not been paid back.
Queue: billing

Message: My order shipped to my old address.
Queue: shipping

Message: The video on the product page will not play.
Queue: technical

Message: I need to update the phone number on my profile.
Queue: account"""

PROMPTS = ("definitions", "examples")


def build(prompt: str, text: str) -> list[dict[str, str]]:
    """The conversation a model sees for one customer message."""
    if prompt == "examples":
        user = f"{INSTRUCTION}\n\n{EXAMPLES}\n\nMessage: {text}\nQueue:"
    else:
        user = f"{INSTRUCTION}\n\nMessage: {text}"
    return [{"role": "system", "content": ROLE}, {"role": "user", "content": user}]
