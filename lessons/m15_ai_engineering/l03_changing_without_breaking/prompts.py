"""The versions of the prompt. A version never changes once it has been measured.

Give every version a name and keep the old ones. "The prompt we had last week" is what
you compare with, and what you go back to when a release goes wrong.
"""

from __future__ import annotations

from lessons.common.llm import Message

# region: v1
V1 = """\
Read the customer message and fill in two fields.
queue: billing, shipping, technical or account
order: the order number, or null if there is none
Answer with one line of JSON, for example {"queue": "billing", "order": null}"""
# endregion

# region: v2
V2 = f"""{V1}

The queues:
- billing: charges, refunds, invoices, prices, payment methods
- shipping: delivery, tracking, parcels that are late, damaged or wrong
- technical: the website, the app or a product not working
- account: sign-in, passwords, profile and personal data
An order number always has five digits."""
# endregion

# region: v3
# No bare example of the format: three solved cases show it instead, and the last one has a
# number that is not an order number.
V3 = """\
Read the customer message and fill in two fields.
queue: billing, shipping, technical or account
order: the order number, or null if there is none
Answer with one line of JSON

The queues:
- billing: charges, refunds, invoices, prices, payment methods
- shipping: delivery, tracking, parcels that are late, damaged or wrong
- technical: the website, the app or a product not working
- account: sign-in, passwords, profile and personal data
An order number always has five digits. Phone numbers, card numbers, prices, dates and codes \
are not order numbers.

Message: The website is very slow today.
{"queue": "technical", "order": null}

Message: Where is order 91827?
{"queue": "shipping", "order": "91827"}

Message: The sign-in code 60606 never arrives.
{"queue": "account", "order": null}"""
# endregion

# region: v4
V4 = f"""{V3}

Message: The gift card 70070 I got for my birthday is refused.
{{"queue": "billing", "order": null}}

Message: I am client 30303. Close my account.
{{"queue": "account", "order": null}}"""
# endregion

VERSIONS = {"v1": V1, "v2": V2, "v3": V3, "v4": V4}

# What the gate compares when nobody says otherwise. Change these two with every release.
IN_USE = "v1"
CANDIDATE = "v4"


def build_messages(version: str, text: str) -> list[Message]:
    """The instructions go in the system prompt and the customer's words in the user turn."""
    return [Message.system(VERSIONS[version]), Message.user(text)]
