"""Two guardrails: one on what goes into the model, one on what comes out.

Both are plain code, so they are fast and give the same verdict every time.
"""

from __future__ import annotations

import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
CARD = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")


# region: input
def passes_luhn(digits: str) -> bool:
    """The checksum every payment card number satisfies."""
    total = 0
    for i, digit in enumerate(int(d) for d in reversed(digits)):
        if i % 2:
            digit = digit * 2 - 9 if digit > 4 else digit * 2
        total += digit
    return total % 10 == 0


def redact(text: str) -> tuple[str, list[str]]:
    """Hide private details from the model and the log."""
    found = []

    def card(match: re.Match) -> str:
        digits = re.sub(r"\D", "", match.group())
        if not passes_luhn(digits):
            return match.group()  # an order number, not a card
        found.append("card number")
        return "[card number]"

    def email(_: re.Match) -> str:
        found.append("email")
        return "[email]"

    return EMAIL.sub(email, CARD.sub(card, text)), found


# endregion

SMALL_WORDS = """
a an and any are as at be but by can do does for from has have if in into is it its may no not
of on or so that the their them then there they this to up was we will with you your yes i my me
our when which who how what where
"""
STOP = frozenset(SMALL_WORDS.split())
DIGITS = "zero one two three four five six seven eight"
NUMBERS = {word: str(i) for i, word in enumerate(DIGITS.split())}


def content_words(text: str) -> list[str]:
    """Lowercase words and numbers that carry meaning, without plural endings."""
    words = re.findall(r"[a-z]+|\d+", text.lower().replace("'s", ""))
    words = [NUMBERS.get(w, w) for w in words if w not in STOP]
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]


# region: output
def support(answer: str, sources: list[str]) -> float:
    """The share of the answer's content words that appear in the sources."""
    known = set(content_words(" ".join(sources)))
    words = content_words(answer)
    if not words:
        return 0.0
    return sum(word in known for word in words) / len(words)


# endregion
