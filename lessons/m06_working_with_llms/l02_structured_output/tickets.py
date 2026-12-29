"""Support messages and the structured ticket each one should become.

Twenty-four messages to an online store, written for this lesson (they are not real
customer data), each with the answer a careful person would give: the queue, whether
it is urgent, and the order number if the message has one.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Ticket:
    text: str
    queue: str
    urgent: bool
    order_id: int | None


TICKETS: tuple[Ticket, ...] = (
    Ticket(
        "I was charged twice for order 48213. Please refund one of them.", "billing", False, 48213
    ),
    Ticket(
        "My parcel for order 77102 was due Monday and still has not arrived. I need it for a trip tomorrow morning!",
        "shipping",
        True,
        77102,
    ),
    Ticket("The app closes every time I open my cart.", "technical", False, None),
    Ticket(
        "Someone signed in to my profile from another country. Lock it right now, please.",
        "account",
        True,
        None,
    ),
    Ticket(
        "Can I get an invoice for order 30954 with my company's tax number on it?",
        "billing",
        False,
        30954,
    ),
    Ticket("Order 61577 arrived crushed and one of the mugs is broken.", "shipping", False, 61577),
    Ticket(
        "The checkout button does nothing when I click it, and the sale ends in an hour. I need to buy this now.",
        "technical",
        True,
        None,
    ),
    Ticket("How do I change the email address I sign in with?", "account", False, None),
    Ticket("You refunded me 20 dollars less than I paid for order 15860.", "billing", False, 15860),
    Ticket(
        "The courier says order 92431 was delivered but nothing is here. It had my medication in it and I need it today.",
        "shipping",
        True,
        92431,
    ),
    Ticket("I get 'error 500' when I try to open my order history.", "technical", False, None),
    Ticket("Please delete my account and all my personal data.", "account", False, None),
    Ticket(
        "My discount code was accepted on order 20418 but the total did not change.",
        "billing",
        False,
        20418,
    ),
    Ticket("Can you send order 55390 to my office instead of my home?", "shipping", False, 55390),
    Ticket("Product photos will not load on my phone.", "technical", False, None),
    Ticket(
        "I am locked out after too many sign-in attempts and I have to approve a payment in the next ten minutes.",
        "account",
        True,
        None,
    ),
    Ticket("There is a fee on my statement that I do not recognize.", "billing", False, None),
    Ticket("Only two of the three items of order 84726 were in the box.", "shipping", False, 84726),
    Ticket("Your website logs me out every few minutes.", "technical", False, None),
    Ticket("I forgot my password and the reset email never arrives.", "account", False, None),
    Ticket(
        "I canceled last week and you still took this month's payment. This is the third time, fix it immediately.",
        "billing",
        True,
        None,
    ),
    Ticket(
        "The tracking page for order 39045 has said 'in transit' for nine days.",
        "shipping",
        False,
        39045,
    ),
    Ticket(
        "The lamp from order 70281 will not turn on, even with a new bulb.",
        "technical",
        False,
        70281,
    ),
    Ticket("I want to stop receiving your newsletter.", "account", False, None),
)
