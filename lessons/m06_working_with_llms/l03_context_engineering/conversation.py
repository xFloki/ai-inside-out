"""The conversation every experiment in this lesson replays.

A support agent for an online store helps one customer with three problems in one
chat: a late parcel, a broken mug and a change of email address. The agent has
three tools. Everything is written for this lesson (it is not real customer data),
so that the same conversation can be replayed under different context strategies
and the only thing that changes is what the model is shown.

The conversation is a flat list of events. Every ``assistant`` event is the output
of one model call, and the input of that call is the system prompt, the tool
definitions and every event before it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

SYSTEM_PROMPT = """\
You are the support agent of Fernhill, an online store for home goods.

Rules:
- Be brief and concrete. One question at a time.
- Look up an order before you say anything about it. Never guess a status or a date.
- Search the policies before you promise a refund, a replacement or a deadline.
- Issue a refund only after the customer has confirmed the amount.
- If you cannot solve the problem with your tools, say so and offer a human agent.
- Never ask for card numbers or passwords.
- Repeat dates, amounts and addresses back to the customer exactly as the tools returned them.
- Do not offer discounts, vouchers or compensation that the policies do not mention.
- Answer in the customer's language. Use plain words, no internal codes or abbreviations.
- When the customer has several problems, finish one before you start the next.
- At the end, ask whether anything else is open, and close politely.

Fernhill ships from one warehouse in Reading with the carrier NorthPost. Support hours are \
Monday to Saturday, 8:00 to 20:00. A human agent can be reached through the "Talk to a person" \
button in the Help section; the usual waiting time is under ten minutes."""

TOOLS = [
    {
        "name": "lookup_order",
        "description": "Get the items, the address, the status and the tracking events of an order.",
        "parameters": {
            "type": "object",
            "properties": {"order_id": {"type": "integer", "description": "The order number."}},
            "required": ["order_id"],
        },
    },
    {
        "name": "search_policies",
        "description": "Search the store's policies. Returns the most relevant policy text.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What to look for."}},
            "required": ["query"],
        },
    },
    {
        "name": "issue_refund",
        "description": "Refund part or all of an order to the original payment method.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer"},
                "amount": {"type": "number", "description": "Amount in dollars."},
                "reason": {"type": "string"},
            },
            "required": ["order_id", "amount", "reason"],
        },
    },
]
TOOLS_TEXT = json.dumps(TOOLS, indent=2)


@dataclass(frozen=True)
class Event:
    """One message of the conversation.

    ``kind`` is ``user``, ``assistant`` (text for the customer), ``tool_call`` (the
    model asking for a tool) or ``tool_result`` (what the tool returned).
    """

    kind: str
    text: str


def _call(name: str, **arguments: object) -> Event:
    return Event("tool_call", json.dumps({"name": name, "arguments": arguments}))


ORDER_77102 = json.dumps(
    {
        "order_id": 77102,
        "placed": "2026-11-30",
        "status": "in_transit",
        "promised_delivery": "2026-12-07",
        "items": [
            {"sku": "LMP-204", "name": "Brass desk lamp", "qty": 1, "price": 64.00},
            {"sku": "BLB-E27", "name": "LED bulb E27, warm", "qty": 2, "price": 4.50},
        ],
        "subtotal": 73.00,
        "shipping_fee": 5.90,
        "total": 78.90,
        "payment": {"method": "card", "last4": "4417", "status": "captured"},
        "shipping_address": "14 Harbor Lane, Portsmouth",
        "shipping_method": "standard, 3 to 5 working days",
        "carrier": "NorthPost",
        "tracking_number": "NP-5520-7714-03",
        "tracking": [
            {"date": "2026-12-01", "event": "Label created"},
            {"date": "2026-12-01", "event": "Picked up from warehouse"},
            {"date": "2026-12-02", "event": "Arrived at sorting center, Reading"},
            {"date": "2026-12-03", "event": "Departed sorting center"},
            {"date": "2026-12-04", "event": "Arrived at depot, Portsmouth"},
            {"date": "2026-12-05", "event": "Out for delivery"},
            {"date": "2026-12-05", "event": "Delivery attempted, nobody home"},
            {"date": "2026-12-06", "event": "Held at depot, Portsmouth"},
            {"date": "2026-12-09", "event": "Held at depot, Portsmouth"},
        ],
    },
    indent=1,
)

LATE_POLICY = """\
Policy 4.2, late deliveries. A parcel is late when it has not arrived two days after the \
promised date. For a late parcel the agent may offer one of: (a) a new delivery attempt on \
a day the customer chooses, at no cost; (b) pickup at the carrier's depot; (c) cancellation \
with a full refund once the carrier has returned the parcel. A parcel held at a depot is \
returned to the warehouse after ten days. If the delay is more than seven days after the \
promised date, the shipping fee is refunded on request. Compensation beyond the shipping \
fee needs a human agent.
Policy 4.3, delivery instructions. The customer may name a neighbor or a safe place for a \
new delivery attempt. The agent repeats the address and the fallback back to the customer. \
The carrier does not leave parcels worth more than 150 dollars with a neighbor.
Policy 4.4, lost parcels. A parcel with no tracking event for ten days is treated as lost. \
The agent offers a replacement or a full refund, and opens a claim with the carrier. The \
customer does not have to wait for the claim to be settled."""

ORDER_61577 = json.dumps(
    {
        "order_id": 61577,
        "placed": "2026-11-18",
        "status": "delivered",
        "delivered": "2026-11-24",
        "items": [
            {"sku": "MUG-SET4", "name": "Stoneware mugs, set of 4", "qty": 1, "price": 37.00},
            {"sku": "TRY-OAK", "name": "Oak serving tray", "qty": 1, "price": 29.00},
        ],
        "subtotal": 66.00,
        "shipping_fee": 5.90,
        "total": 71.90,
        "payment": {"method": "card", "last4": "4417", "status": "captured"},
        "shipping_address": "14 Harbor Lane, Portsmouth",
        "shipping_method": "standard, 3 to 5 working days",
        "carrier": "NorthPost",
        "tracking_number": "NP-5518-2290-41",
        "tracking": [
            {"date": "2026-11-18", "event": "Label created"},
            {"date": "2026-11-19", "event": "Picked up from warehouse"},
            {"date": "2026-11-21", "event": "Arrived at sorting center, Reading"},
            {"date": "2026-11-22", "event": "Arrived at depot, Portsmouth"},
            {"date": "2026-11-24", "event": "Out for delivery"},
            {"date": "2026-11-24", "event": "Delivered, signed by D. Keller"},
        ],
    },
    indent=1,
)

DAMAGE_POLICY = """\
Policy 6.1, damaged items. Damage must be reported within 30 days of delivery. The customer \
does not have to send a broken item back. For a set where only some pieces are damaged, \
refund the damaged pieces in proportion to the set price, or replace the whole set if the \
customer prefers and the set is in stock. Ask for one photo of the damage before a refund \
above 50 dollars; below that, no photo is needed. Refunds go to the original payment method \
and take three to five working days.
Policy 6.2, wrong items. If the customer received an item they did not order, send the right \
item at no cost and email a prepaid label for the wrong one. The customer has 14 days to \
send it back. Do not charge for the wrong item if it is worth less than 10 dollars.
Policy 6.3, missing items. If an item is missing from the box, check the order for a split \
shipment first. If there is none, send the missing item or refund it, as the customer prefers."""

REFUND_RESULT = json.dumps(
    {"refund_id": "RF-90317", "order_id": 61577, "amount": 18.50, "status": "issued"}, indent=1
)

EMAIL_POLICY = """\
Policy 9.3, changing the sign-in email. The customer changes it under Profile, Sign-in and \
security. A confirmation link is sent to the new address and is valid for 24 hours. Until \
the link is opened, the old address stays active. An agent cannot change the address for \
the customer. Past orders and receipts stay with the profile.
Policy 9.4, closing a profile. The customer can close the profile under Profile, Privacy. \
Open orders are completed first. Invoices are kept for the period the law requires, and all \
other personal data is deleted within 30 days."""

EVENTS: tuple[Event, ...] = (
    # Round 1: the late parcel
    Event("user", "Hi, my order 77102 was due on December 7 and it is still not here."),
    _call("lookup_order", order_id=77102),
    Event("tool_result", ORDER_77102),
    Event(
        "assistant",
        "I found it. NorthPost tried to deliver on December 5, nobody was home, and the parcel "
        "has been held at their Portsmouth depot since December 6. Let me check what I can offer.",
    ),
    # Round 2
    Event("user", "Nobody left a note. What are my options?"),
    _call("search_policies", query="late delivery parcel held at depot options"),
    Event("tool_result", LATE_POLICY),
    Event(
        "assistant",
        "You can have it delivered again on a day you choose, pick it up at the depot, or cancel "
        "for a full refund. Which do you prefer?",
    ),
    # Round 3
    Event(
        "user",
        "Deliver it again, please. Thursday works, but leave it with my neighbor at number 16 if I am out.",
    ),
    Event(
        "assistant",
        "Done: new delivery on Thursday, December 11, to 14 Harbor Lane, with number 16 as the "
        "fallback. Anything else?",
    ),
    # Round 4: the broken mug
    Event("user", "Yes. In an older order, 61577, two of the four mugs arrived broken."),
    _call("lookup_order", order_id=61577),
    Event("tool_result", ORDER_61577),
    Event(
        "assistant",
        "I see the set of 4 stoneware mugs, delivered on November 24. I am checking the policy "
        "for damaged items.",
    ),
    # Round 5
    Event("user", "Do I have to send the broken ones back?"),
    _call("search_policies", query="damaged item refund part of a set return needed"),
    Event("tool_result", DAMAGE_POLICY),
    Event(
        "assistant",
        "No, keep them. Two of four mugs from a 37.00 dollar set is a refund of 18.50 dollars, "
        "or I can replace the whole set. Which would you like?",
    ),
    # Round 6
    Event("user", "The refund of 18.50 is fine."),
    _call("issue_refund", order_id=61577, amount=18.50, reason="2 of 4 mugs broken on arrival"),
    Event("tool_result", REFUND_RESULT),
    Event(
        "assistant",
        "Refund RF-90317 of 18.50 dollars is issued to your original payment method. It takes "
        "three to five working days.",
    ),
    # Round 7: the email address
    Event(
        "user",
        "Thanks. Last thing: I want to sign in with dana.keller@example.org instead of my old address.",
    ),
    _call("search_policies", query="change sign-in email address"),
    Event("tool_result", EMAIL_POLICY),
    Event(
        "assistant",
        "You change it yourself under Profile, Sign-in and security. A confirmation link goes to "
        "dana.keller@example.org and is valid for 24 hours. I cannot change it for you.",
    ),
    # Round 8
    Event("user", "Will my old orders still be there after I change it?"),
    Event("assistant", "Yes. Past orders and receipts stay with your profile."),
    # Round 9: questions that need the start of the conversation
    Event(
        "user", "Good. Remind me, which day is the lamp coming, and where does it go if I am out?"
    ),
    Event(
        "assistant",
        "Thursday, December 11, to 14 Harbor Lane. If you are out, it goes to your neighbor at "
        "number 16.",
    ),
    # Round 10
    Event("user", "And the shipping fee for that late parcel, can I get it back?"),
    _call("search_policies", query="late delivery shipping fee refund"),
    Event("tool_result", LATE_POLICY),
    Event(
        "assistant",
        "Not yet: the fee is refunded when the delay is more than seven days after the promised "
        "date. December 11 is four days after December 7. If Thursday's delivery fails too, "
        "write to us and we will refund it.",
    ),
    # Round 11
    Event("user", "Fair enough. Can you put all of today in one message for my records?"),
    Event(
        "assistant",
        "Order 77102 (brass desk lamp): new delivery on Thursday, December 11, to 14 Harbor Lane, "
        "fallback neighbor at number 16. Order 61577: refund RF-90317 of 18.50 dollars for two "
        "broken mugs, three to five working days. Email: you change it under Profile, Sign-in and "
        "security, and confirm from dana.keller@example.org within 24 hours.",
    ),
    # Round 12
    Event("user", "Perfect, thank you."),
    Event("assistant", "You are welcome, Dana. Have a good week."),
)

#: Things said early that the agent needs later, each with the spellings that count as
#: "still there". A strategy remembers a fact at a call when one of them is somewhere in
#: the context it sends.
FACTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("new delivery day", ("December 11", "Dec 11")),
    ("fallback: the neighbor", ("neighbor",)),
    ("refund amount", ("18.50",)),
    ("refund id", ("RF-90317",)),
    ("new email", ("dana.keller@example.org",)),
)
