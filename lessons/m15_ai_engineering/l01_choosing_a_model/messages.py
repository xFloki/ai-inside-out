"""The job: send a customer message to one of four queues. Eighty messages, two sets.

``PLAIN`` is the test of the prompting lesson (m06 l01): forty messages that say what they
are about. ``MIXED`` was written for this lesson, before any model had seen it: forty
messages that also touch the business of another queue, the way real ones do. "The button
to download my invoice gives me an empty file" talks about an invoice, and the button is
what is broken.

All of them are made up. The label is the queue that can solve the problem.
"""

from __future__ import annotations

from dataclasses import dataclass

QUEUES = ("billing", "shipping", "technical", "account")


@dataclass(frozen=True)
class Message:
    text: str
    queue: str


def _messages(by_queue: dict[str, tuple[str, ...]]) -> tuple[Message, ...]:
    return tuple(Message(text, queue) for queue in QUEUES for text in by_queue[queue])


PLAIN = _messages(
    {
        "billing": (
            "I was charged twice for the same order.",
            "Can I get an invoice with my company's tax number on it?",
            "You refunded me 20 dollars less than I paid.",
            "Why did the price go up at checkout compared to the product page?",
            "My discount code was accepted but the total did not change.",
            "I canceled last week and you still took this month's payment.",
            "How long does a refund take to show up on my card?",
            "There is a fee on my statement that I do not recognize.",
            "I want to pay by bank transfer instead of card. Is that possible?",
            "The receipt you emailed shows the wrong amount.",
        ),
        "shipping": (
            "My parcel was due on Monday and it still has not arrived.",
            "The tracking page has said 'in transit' for nine days.",
            "The box arrived crushed and one of the mugs is broken.",
            "Can you send my order to my office instead of my home?",
            "Do you deliver to Norway, and how long does it take?",
            "The courier says it was delivered but nothing is here.",
            "I got someone else's package by mistake.",
            "Is there any way to get it by Friday? It is a birthday present.",
            "Only two of the three items I ordered were in the box.",
            "Where do I find the tracking number for my order?",
        ),
        "technical": (
            "The app closes every time I open my cart.",
            "The checkout button does nothing when I click it.",
            "Product photos will not load on my phone.",
            "The search bar returns no results for anything I type.",
            "I get 'error 500' when I try to open my order history.",
            "The page keeps reloading in a loop on Safari.",
            "The lamp I bought will not turn on, even with a new bulb.",
            "Your website logs me out every few minutes.",
            "The size filter on the shoes page does not work.",
            "I cannot upload a photo with my review. It just spins forever.",
        ),
        "account": (
            "I forgot my password and the reset email never arrives.",
            "How do I change the email address I sign in with?",
            "Please delete my account and all my personal data.",
            "Someone signed in to my profile from another country.",
            "I want to stop receiving your newsletter.",
            "Can I merge my two profiles into one?",
            "My name is spelled wrong on my profile and I cannot edit it.",
            "How do I turn on two-step verification?",
            "It says my email is already registered, but I never signed up.",
            "I am locked out after too many sign-in attempts.",
        ),
    }
)

# region: mixed
MIXED = _messages(
    {
        "billing": (
            "The parcel went back to you a month ago. When do I get my money?",
            "I was charged for express delivery, but I chose the free option.",
            "The app shows one price and my bank shows another.",
            "Please put my company's name on the invoice, not the name on my profile.",
            "My saved card has expired. Which other cards do you take?",
            "I closed my account in May and you charged me again in June.",
            "The box was so late that the courier said I would get the delivery fee back.",
            "Is tax included in the prices on the website?",
            "The headphones went back last week and my card still shows nothing.",
            "I signed up for the free trial and there is a payment on my statement.",
        ),
        "shipping": (
            "I paid extra to have it on Friday, and today is Monday.",
            "Your app says 'delivered'. My doorstep disagrees.",
            "I ordered a blue kettle and opened a box with a red one.",
            "The screen of the tablet was already cracked when I opened the box.",
            "My neighbor signed for something and now nobody can find it.",
            "I moved house yesterday and the order is already on its way.",
            "The website has shown the parcel in the same city since Tuesday.",
            "Will it reach me before I go on holiday on the 12th?",
            "I paid for two chairs and only one came.",
            "Can the driver leave it with the shop downstairs?",
        ),
        "technical": (
            "Every time I press 'Pay', the page goes white.",
            "The tracking map is blank on my phone but fine on my laptop.",
            "My new headphones only play sound on the left side.",
            "The box for the discount code will not let me type.",
            "The kettle arrived on time and looks lovely. It does not heat water.",
            "I sign in without trouble, and then the app freezes on the home screen.",
            "The button to download my invoice gives me an empty file.",
            "Since the last update the app drains my battery in an hour.",
            "The delivery form crashes when I pick a country.",
            "The robot vacuum I got last week keeps driving in circles.",
        ),
        "account": (
            "My sign-in code goes to a phone I no longer own.",
            "The app keeps telling me my password is wrong, and it is not.",
            "Which of my personal details do you give to the courier?",
            "Someone I used to live with still knows our shared password.",
            "Send me a copy of everything you know about me.",
            "I got married. How do I change my last name?",
            "I opened two profiles by accident. Please keep the one with my orders.",
            "The website says nobody has my email, but I signed up last week to buy a lamp.",
            "How do I sign out on the tablet I sold?",
            "You have my birthday wrong, so my birthday discount came in March.",
        ),
    }
)
# endregion

SETS = {"plain": PLAIN, "mixed": MIXED}
