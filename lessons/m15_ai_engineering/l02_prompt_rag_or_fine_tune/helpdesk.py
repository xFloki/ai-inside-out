"""The help desk every experiment in this lesson runs on.

Fernhollow Bikes is an invented bike rental and repair shop in the invented town of Lake
Mirren. Nothing below is true of any real business, which is the point: a model cannot have
read these facts during pretraining, so whatever it answers correctly it got from us.

Each fact has the sentence a help-desk page would hold, the question a customer asks, a
second question with other words for the same thing, and the short answers that count as
right. ``CHANGES`` are six facts the shop changes later, to see which method keeps up.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

SHOP = "Fernhollow Bikes"

# The house format: every reply is one JSON object with a topic from this list and the reply.
TOPICS = ("rentals", "repairs", "sales", "visiting", "tours")


@dataclass(frozen=True)
class Fact:
    id: str
    text: str  # the sentence on the shop's help page
    question: str  # how a customer asks it
    paraphrase: str  # the same question in other words
    answers: tuple[str, ...]  # any of these in the reply counts as right (lowercase)
    topic: str  # one of TOPICS


FACTS: tuple[Fact, ...] = (
    Fact(
        "hours-week",
        "Fernhollow Bikes is open from 8 am to 6 pm, Monday to Friday.",
        "What are your opening hours on weekdays?",
        "Until what time can I come by on a Tuesday?",
        ("6 pm", "6pm", "6:00", "18:00", "six"),
        "visiting",
    ),
    Fact(
        "hours-sat",
        "On Saturdays Fernhollow Bikes opens from 9 am to 1 pm and is closed on Sundays.",
        "Are you open on Saturday?",
        "Can I pick up a bike on a Saturday afternoon?",
        ("1 pm", "1pm", "13:00", "9 am to 1"),
        "visiting",
    ),
    Fact(
        "rent-day",
        "A city bike costs 18 dollars a day to rent.",
        "How much does a city bike cost per day?",
        "What is the daily price of renting a city bike?",
        ("18",),
        "rentals",
    ),
    Fact(
        "rent-ebike",
        "An electric bike costs 42 dollars a day to rent.",
        "How much is an electric bike for one day?",
        "What do you charge to rent an e-bike for a day?",
        ("42",),
        "rentals",
    ),
    Fact(
        "deposit",
        "Every rental needs a deposit of 150 dollars, returned when the bike comes back.",
        "Do I have to pay a deposit to rent a bike?",
        "How much money do you hold while I have a rental?",
        ("150",),
        "rentals",
    ),
    Fact(
        "id",
        "To rent a bike you must show a photo ID and be at least 16 years old.",
        "How old do I have to be to rent a bike?",
        "What is the minimum age for renting?",
        ("16", "sixteen"),
        "rentals",
    ),
    Fact(
        "helmet",
        "Helmets are lent free with every rental.",
        "Do helmets cost extra?",
        "Will I have to pay for a helmet when I rent?",
        ("free", "no charge", "included", "no extra"),
        "rentals",
    ),
    Fact(
        "late",
        "A bike returned late costs 5 dollars for every hour it is late.",
        "What happens if I bring the bike back late?",
        "Is there a fee for returning a rental after the agreed time?",
        ("5 dollars", "$5", "5 an hour", "5 per hour", "five dollars"),
        "rentals",
    ),
    Fact(
        "returns",
        "Bikes bought at Fernhollow Bikes can be returned within 30 days with the receipt.",
        "How long do I have to return a bike I bought?",
        "Within how many days can I bring back a purchase?",
        ("30", "thirty"),
        "sales",
    ),
    Fact(
        "warranty",
        "New bikes come with a 3-year warranty on the frame.",
        "How long is the warranty on a new bike's frame?",
        "For how many years is the frame of a new bike covered?",
        ("3 year", "3-year", "three year", "3 years", "three"),
        "sales",
    ),
    Fact(
        "tuneup",
        "A basic tune-up costs 35 dollars and takes one day.",
        "How much is a basic tune-up?",
        "What is the price of a standard bike service?",
        ("35",),
        "repairs",
    ),
    Fact(
        "flat",
        "Fixing a flat tire costs 12 dollars, and it is done while you wait.",
        "How much do you charge to fix a flat tire?",
        "What does a puncture repair cost?",
        ("12",),
        "repairs",
    ),
    Fact(
        "booking",
        "Repairs are booked by phone at 555-0142.",
        "How do I book a repair?",
        "What number do I call to schedule a repair?",
        ("555-0142", "5550142", "555 0142"),
        "repairs",
    ),
    Fact(
        "parking",
        "Customers can park for free behind the shop, on Willow Lane.",
        "Where can I park when I visit?",
        "Is there parking near the shop?",
        ("willow",),
        "visiting",
    ),
    Fact(
        "address",
        "Fernhollow Bikes is at 27 Harbor Street in Lake Mirren.",
        "What is your address?",
        "Where is the shop located?",
        ("27 harbor", "harbor street"),
        "visiting",
    ),
    Fact(
        "payment",
        "The shop takes cards and cash, and mobile payments with the Lakepay app.",
        "Which app can I pay with?",
        "Is there a phone app you accept for payment?",
        ("lakepay",),
        "visiting",
    ),
    Fact(
        "kids",
        "Children's bikes can be rented for 9 dollars a day.",
        "How much is a kid's bike to rent?",
        "What is the daily price for a children's bike?",
        ("9 dollars", "$9", "9 a day", "9 per day", "nine"),
        "rentals",
    ),
    Fact(
        "trailer",
        "A child trailer can be added to any rental for 10 dollars a day.",
        "Do you rent child trailers?",
        "Can I get a trailer for my toddler with the rental?",
        ("10",),
        "rentals",
    ),
    Fact(
        "lock",
        "Every rental comes with a lock, and a lost lock costs 25 dollars.",
        "What do I pay if I lose the lock?",
        "Is there a charge for a lock that goes missing?",
        ("25",),
        "rentals",
    ),
    Fact(
        "insurance",
        "Theft insurance for a rental costs 4 dollars a day.",
        "Can I insure a rental against theft?",
        "How much is theft cover for a rented bike?",
        ("4 dollars", "$4", "4 a day", "4 per day", "four"),
        "rentals",
    ),
    Fact(
        "group",
        "Groups of 6 or more get 15 percent off rentals.",
        "Is there a discount for groups?",
        "Do larger parties pay less to rent?",
        ("15",),
        "rentals",
    ),
    Fact(
        "student",
        "Students get 10 percent off repairs with a student card.",
        "Do students get a discount?",
        "Is there a student price for repairs?",
        ("10",),
        "repairs",
    ),
    Fact(
        "tour",
        "A guided lake tour leaves every Saturday at 10 am and costs 30 dollars.",
        "When does the guided tour leave?",
        "What time does the Saturday lake tour start?",
        ("10 am", "10am", "10:00"),
        "tours",
    ),
    Fact(
        "tour-length",
        "The guided lake tour is 24 kilometers long and takes about three hours.",
        "How long is the guided tour?",
        "How many kilometers does the lake tour cover?",
        ("24", "three hours", "3 hours"),
        "tours",
    ),
    Fact(
        "rain",
        "Rentals can be cancelled for free until 8 am on the day, if it rains.",
        "Can I cancel my rental if it rains?",
        "What if the weather is bad on my rental day?",
        ("free", "8 am", "8am", "no charge"),
        "rentals",
    ),
    Fact(
        "delivery",
        "The shop delivers rental bikes to hotels in Lake Mirren for 8 dollars.",
        "Can you deliver a bike to my hotel?",
        "Do you bring rentals to where I am staying?",
        ("8 dollars", "$8", "eight"),
        "rentals",
    ),
    Fact(
        "storage",
        "Winter storage for a bike costs 60 dollars for the whole season.",
        "Do you store bikes over the winter?",
        "How much does it cost to keep my bike with you during winter?",
        ("60",),
        "repairs",
    ),
    Fact(
        "trade",
        "Old bikes can be traded in for up to 40 percent off a new one.",
        "Can I trade in my old bike?",
        "Will you take my used bike as part payment for a new one?",
        ("40",),
        "sales",
    ),
    Fact(
        "dog",
        "The shop dog is a beagle called Pickle.",
        "What is the name of the shop dog?",
        "What do you call the beagle in the shop?",
        ("pickle",),
        "visiting",
    ),
    Fact(
        "owner",
        "Fernhollow Bikes was founded in 2009 by Marta Quill.",
        "Who founded Fernhollow Bikes?",
        "Who started the shop?",
        ("marta", "quill"),
        "visiting",
    ),
)

# Six facts the shop changes later. The question stays the same; the right answer moves.
CHANGES: dict[str, tuple[str, tuple[str, ...]]] = {
    "rent-day": ("A city bike costs 22 dollars a day to rent.", ("22",)),
    "deposit": (
        "Every rental needs a deposit of 200 dollars, returned when the bike comes back.",
        ("200",),
    ),
    "returns": (
        "Bikes bought at Fernhollow Bikes can be returned within 45 days with the receipt.",
        ("45", "forty-five"),
    ),
    "booking": ("Repairs are booked by phone at 555-0199.", ("555-0199", "5550199", "555 0199")),
    "tuneup": ("A basic tune-up costs 48 dollars and takes one day.", ("48",)),
    "tour": (
        "A guided lake tour leaves every Saturday at 2 pm and costs 30 dollars.",
        ("2 pm", "2pm", "14:00"),
    ),
}

# Questions about the world, not the shop, to see what a fine-tune does to what the model
# already knew. Short factual answers that a 0.6B model gets right before any training.
GENERAL: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("What is the capital of France?", ("paris",)),
    ("What is the capital of Japan?", ("tokyo",)),
    ("How many days are there in a week?", ("7", "seven")),
    ("What is 12 times 12?", ("144",)),
    ("What gas do plants take in to make food?", ("carbon dioxide", "co2", "co₂")),
    ("What is the largest planet in our solar system?", ("jupiter",)),
    ("Who wrote Romeo and Juliet?", ("shakespeare",)),
    ("What is the boiling point of water in Celsius at sea level?", ("100",)),
    ("What is the chemical symbol for gold?", ("au",)),
    ("How many continents are there?", ("7", "seven")),
    ("What language is mainly spoken in Brazil?", ("portuguese",)),
    ("What is the square root of 81?", ("9", "nine")),
    ("Which ocean is the largest?", ("pacific",)),
    ("What is the freezing point of water in Fahrenheit?", ("32",)),
    ("How many legs does a spider have?", ("8", "eight")),
    ("What is the capital of Italy?", ("rome",)),
    ("What planet is known as the Red Planet?", ("mars",)),
    ("How many minutes are in an hour?", ("60", "sixty")),
    ("What is the longest river in South America?", ("amazon",)),
    ("In which country are the pyramids of Giza?", ("egypt",)),
)


def facts_after_change() -> tuple[Fact, ...]:
    """The help page after the shop changed six facts."""
    out = []
    for fact in FACTS:
        if fact.id in CHANGES:
            text, answers = CHANGES[fact.id]
            fact = Fact(fact.id, text, fact.question, fact.paraphrase, answers, fact.topic)
        out.append(fact)
    return tuple(out)


def is_right(reply: str, answers: tuple[str, ...]) -> bool:
    """True if the reply contains any accepted answer as whole words (case is ignored)."""
    low = reply.lower()
    return any(re.search(rf"(?<![\w.]){re.escape(a)}(?!\w)", low) for a in answers)


# Other questions about the world, never used as a test. The careful fine-tune trains on them,
# with the base model's own answers, so that it keeps answering such questions the way it did.
REPLAY: tuple[str, ...] = (
    "What is the capital of Spain?",
    "What is the capital of Germany?",
    "What is the capital of Canada?",
    "How many hours are in a day?",
    "What is 9 times 7?",
    "What is 15 plus 27?",
    "What color is the sky on a clear day?",
    "What do bees make?",
    "What is the largest mammal?",
    "Who painted the Mona Lisa?",
    "How many sides does a triangle have?",
    "What is the chemical symbol for water?",
    "What is the closest star to Earth?",
    "What is the main language spoken in Mexico?",
    "How many months are in a year?",
    "What is frozen water called?",
    "What is the tallest mountain in the world?",
    "Which animal is known as the king of the jungle?",
    "What is the opposite of hot?",
    "How many players are on a soccer team on the field?",
    "What metal is liquid at room temperature?",
    "What is the capital of Australia?",
    "What do caterpillars turn into?",
    "How many wheels does a bicycle have?",
    "What is the currency of Japan?",
    "What is 100 divided by 4?",
    "Which planet is closest to the Sun?",
    "What organ pumps blood through the body?",
    "What is the capital of Egypt?",
    "In which continent is Kenya?",
)
