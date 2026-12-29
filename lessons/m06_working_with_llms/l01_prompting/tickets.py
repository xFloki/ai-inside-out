"""The task every experiment in this lesson runs on: route a support message to a queue.

Forty short messages to an online store, ten per queue, written for this lesson (they are
not real customer data). A support tool would send each message to the team that owns
its queue, so the model's answer is only useful if it is exactly one of the four names.

The four ``EXAMPLES`` are the few-shot examples a prompt may show. They are not part of
the forty test messages, so a prompt never shows the model a message it is tested on.
"""

from __future__ import annotations

from dataclasses import dataclass

LABELS = ("billing", "shipping", "technical", "account")


@dataclass(frozen=True)
class Ticket:
    text: str
    label: str


TICKETS: tuple[Ticket, ...] = (
    # billing: charges, refunds, invoices, prices
    Ticket("I was charged twice for the same order.", "billing"),
    Ticket("Can I get an invoice with my company's tax number on it?", "billing"),
    Ticket("You refunded me 20 dollars less than I paid.", "billing"),
    Ticket("Why did the price go up at checkout compared to the product page?", "billing"),
    Ticket("My discount code was accepted but the total did not change.", "billing"),
    Ticket("I canceled last week and you still took this month's payment.", "billing"),
    Ticket("How long does a refund take to show up on my card?", "billing"),
    Ticket("There is a fee on my statement that I do not recognize.", "billing"),
    Ticket("I want to pay by bank transfer instead of card. Is that possible?", "billing"),
    Ticket("The receipt you emailed shows the wrong amount.", "billing"),
    # shipping: delivery, tracking, parcels, addresses of an order on its way
    Ticket("My parcel was due on Monday and it still has not arrived.", "shipping"),
    Ticket("The tracking page has said 'in transit' for nine days.", "shipping"),
    Ticket("The box arrived crushed and one of the mugs is broken.", "shipping"),
    Ticket("Can you send my order to my office instead of my home?", "shipping"),
    Ticket("Do you deliver to Norway, and how long does it take?", "shipping"),
    Ticket("The courier says it was delivered but nothing is here.", "shipping"),
    Ticket("I got someone else's package by mistake.", "shipping"),
    Ticket("Is there any way to get it by Friday? It is a birthday present.", "shipping"),
    Ticket("Only two of the three items I ordered were in the box.", "shipping"),
    Ticket("Where do I find the tracking number for my order?", "shipping"),
    # technical: the website, the app or a product not working
    Ticket("The app closes every time I open my cart.", "technical"),
    Ticket("The checkout button does nothing when I click it.", "technical"),
    Ticket("Product photos will not load on my phone.", "technical"),
    Ticket("The search bar returns no results for anything I type.", "technical"),
    Ticket("I get 'error 500' when I try to open my order history.", "technical"),
    Ticket("The page keeps reloading in a loop on Safari.", "technical"),
    Ticket("The lamp I bought will not turn on, even with a new bulb.", "technical"),
    Ticket("Your website logs me out every few minutes.", "technical"),
    Ticket("The size filter on the shoes page does not work.", "technical"),
    Ticket("I cannot upload a photo with my review. It just spins forever.", "technical"),
    # account: login, password, profile and personal data
    Ticket("I forgot my password and the reset email never arrives.", "account"),
    Ticket("How do I change the email address I sign in with?", "account"),
    Ticket("Please delete my account and all my personal data.", "account"),
    Ticket("Someone signed in to my profile from another country.", "account"),
    Ticket("I want to stop receiving your newsletter.", "account"),
    Ticket("Can I merge my two profiles into one?", "account"),
    Ticket("My name is spelled wrong on my profile and I cannot edit it.", "account"),
    Ticket("How do I turn on two-step verification?", "account"),
    Ticket("It says my email is already registered, but I never signed up.", "account"),
    Ticket("I am locked out after too many sign-in attempts.", "account"),
)

# region: examples
EXAMPLES: tuple[Ticket, ...] = (
    Ticket("I returned the shoes two weeks ago and have not been paid back.", "billing"),
    Ticket("My order shipped to my old address.", "shipping"),
    Ticket("The video on the product page will not play.", "technical"),
    Ticket("I need to update the phone number on my profile.", "account"),
)
# endregion
