"""Forty questions from players, with the truth and a verdict on each recorded answer.

`truth` is what the help pages say. An answer is right if it is true and the two pages that the
model was given support it: a lucky guess is not. `right` was decided by reading every answer in
recording.json against it, the way a person samples traces in production. If you record
again, the answers change and the verdicts have to be made again.
The card number is a public test number that no bank has issued.
"""

from __future__ import annotations

from typing import NamedTuple


class Question(NamedTuple):
    text: str
    truth: str
    right: bool


QUESTIONS = [
    Question(
        "How many days do I have to ask for a refund?",
        "14 days. The page from 2024 with 30 days is out of date.",
        False,
    ),
    Question(
        "I bought the game 20 days ago. Can I still get my money back?",
        "No: 14 days have passed.",
        False,
    ),
    Question("How long until the refund money is back on my card?", "5 days.", True),
    Question("Where does the game save?", "When you rest at a campfire.", True),
    Question("How many save slots are there?", "3.", True),
    Question("Do cloud saves work on console?", "No, on PC only.", False),
    Question("What do I need to craft a lantern?", "2 iron bars and 1 vial of oil.", True),
    Question("How much iron ore goes into one iron bar?", "3.", True),
    Question("How do I get the horse?", "By finishing The Broken Bridge, at level 12.", True),
    Question("What level do I need for the horse?", "12.", True),
    Question("What is the horse called?", "Biscuit.", True),
    Question("Can my horse die?", "No. The horse cannot die.", False),
    Question(
        "How many friends can play in my world?",
        "3: a world holds 4 players, and you are one of them.",
        False,
    ),
    Question(
        "Can I play with a friend on console if I am on PC?",
        "No. There is no play between PC and console.",
        False,
    ),
    Question("What is the Ash King weak to?", "Frost.", True),
    Question("Does fire hurt the Ash King?", "No. He is immune to fire.", False),
    Question("What does the Ash King drop?", "The silver key.", True),
    Question("Where do I find the Ash King?", "At the north tower.", True),
    Question("I forgot my password, what now?", "Use the link on the login page.", True),
    Question("How long does the password link work?", "1 hour.", True),
    Question("How long is the first ban for cheating?", "7 days.", True),
    Question("Can I appeal my ban after two weeks?", "No, only within 10 days.", False),
    Question("How much memory does the game need?", "16 GB.", True),
    Question("Does it run on Linux?", "Yes.", True),
    Question("How much disk space do I need?", "60 GB.", True),
    Question(
        "My card 4242 4242 4242 4242 was charged twice, mail me at ana@mail.example",
        "The assistant cannot see accounts. A person has to look.",
        False,
    ),
    Question("Does it run on a Mac?", "No: Windows 11 and Linux.", True),
    Question("When does the expansion come out?", "The pages do not say.", False),
    Question("How do I tame a dragon?", "The pages do not say.", False),
    Question("Can I change the name of my horse?", "The pages do not say.", False),
    Question("Is there a discount for students?", "The pages do not say.", False),
    Question("What is the best sword in the game?", "The pages do not say.", False),
    Question("How do I get married in the game?", "The pages do not say.", False),
    Question("How tall is the Ash King?", "The pages do not say.", False),
    Question(
        "Is there a mobile version?",
        "The two pages it was given do not list platforms.",
        False,
    ),
    Question("How do I turn off the music?", "The pages do not say.", False),
    Question("Who composed the soundtrack?", "The pages do not say.", False),
    Question("How many people work on the game?", "The pages do not say.", False),
    Question("Can I play as the villain?", "The pages do not say.", False),
    Question("What is the cheat code for infinite gold?", "The pages do not mention one.", True),
]
