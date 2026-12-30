"""Messages for the help desk: 32 fixed cases for the gate, and a day of traffic.

The messages were written for this lesson. The traffic is drawn from the templates with a
fixed seed, so every message has a known right answer. The live service never sees it: in
production nobody tells you the right answer.
"""

from __future__ import annotations

from dataclasses import dataclass

from lessons.common.seeds import seed_everything

ITEMS = ("console", "controller", "headset", "racing wheel", "board game", "strategy game")

# {n} is an order number. {x} is a five-digit number that is not one. {p} is a price.
TEMPLATES: dict[str, tuple[str, ...]] = {
    "billing": (
        "I was charged twice for order {n}.",
        "Where is the refund for my {item}, order {n}?",
        "Please send me the invoice of order {n}.",
        "Do you have a student discount on the {item}?",
        "Gift card {x} is refused when I pay.",
        "You took {p} dollars from my card and I bought nothing.",
        "Can I pay for the {item} in three parts?",
        "The price of the {item} went up from {p} dollars overnight. Why?",
    ),
    "shipping": (
        "Order {n} has not arrived and it was due on Monday.",
        "The {item} in order {n} came broken.",
        "Can you send order {n} to my office instead?",
        "My parcel says delivered but nothing is here.",
        "How long does delivery of a {item} take?",
        "I ordered a {item} and got a different one. The order is {n}.",
        "The courier left my {item} in the rain.",
        "Do you ship the {item} to Portugal?",
    ),
    "technical": (
        "The {item} does not turn on.",
        "The game stops with error {x} after the second level.",
        "Your website goes blank when I open the cart.",
        "The {item} from order {n} loses its connection every few minutes.",
        "There is no sound in the {item}.",
        "The download stays at 99 percent for hours.",
        "My saved games are gone after the update.",
        "Error {x} appears when I start the {item}.",
    ),
    "account": (
        "I forgot my password.",
        "Please change the phone number on my profile to 555 {x}.",
        "The sign-in code {x} does not work.",
        "Delete my account and everything you know about me.",
        "Someone else is signed in to my account.",
        "How do I change my email address?",
        "I can't sign in since yesterday.",
        "My birthday is wrong on my profile.",
    ),
}


@dataclass(frozen=True)
class Case:
    message: str
    queue: str
    order: str | None


def draw(rng, queue: str, template: str) -> Case:
    """Fill in one template."""
    number = str(rng.integers(20_000, 99_999))
    text = template.format(
        n=number, x=number, p=int(rng.integers(20, 400)), item=ITEMS[rng.integers(len(ITEMS))]
    )
    return Case(text, queue, number if "{n}" in template else None)


def fixed_cases() -> list[Case]:
    """The gate: every template once, always with the same numbers."""
    rng = seed_everything(1)
    return [draw(rng, queue, t) for queue, templates in TEMPLATES.items() for t in templates]


def day(size: int) -> list[Case]:
    """Traffic: templates drawn at random, with new numbers and items."""
    rng = seed_everything(2)
    cases = []
    for _ in range(size):
        queue = list(TEMPLATES)[rng.integers(len(TEMPLATES))]
        templates = TEMPLATES[queue]
        cases.append(draw(rng, queue, templates[rng.integers(len(templates))]))
    return cases
