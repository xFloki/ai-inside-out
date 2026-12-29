"""Six customer questions, and two sets of replies to test the checks on.

ILLUSTRATIVE: the replies were written by hand for this lesson. No model produced them, and
they say nothing about how well either prompt works. ``record.py`` replaces them with real
replies from Claude when you run it with your own API key.
"""

from __future__ import annotations

from dataclasses import dataclass


# region: cases
@dataclass(frozen=True)
class Case:
    """A question, what the reply must mention, and words that would be a false promise."""

    id: str
    question: str
    needs: tuple[str, ...]  # all of them, in lowercase
    forbidden: tuple[str, ...] = ()


CASES = (
    Case(
        "broken",
        "A bowl from my order arrived broken. Do I have to pay to send it back?",
        needs=("photo",),
    ),
    Case(
        "seven weeks",
        "I bought a vase seven weeks ago and never used it. Can I return it?",
        needs=("30 days",),
        forbidden=("refund",),
    ),
    Case(
        "refund date",
        "You received my return yesterday. When will I see the money?",
        needs=("5 working days",),
    ),
    Case(
        "Norway",
        "Do you ship to Norway?",
        needs=("norway", "person will"),
        forbidden=("yes", "we ship to norway"),
    ),
    Case(
        "changed mind",
        "If I change my mind about a mug, do I get the full price back?",
        needs=("4.90",),
    ),
    Case(
        "no tracking",
        "I ordered this morning and the tracking page is empty. Is something wrong?",
        needs=("24 hours",),
    ),
)
# endregion

BEFORE = {
    "broken": (
        "Thank you so much for getting in touch with us about your order. I am very sorry to "
        "hear that one of the bowls you ordered did not survive its journey to you, and I "
        "completely understand how disappointing that must be when you have been looking "
        "forward to it. Please rest assured that you will not have to pay anything at all to "
        "send it back in this situation. If you send us a photo of the broken bowl within 14 "
        "days, we will send you a new one for free. Please let us know if there is anything "
        "else that we can do for you today."
    ),
    "seven weeks": (
        "Unused items can be returned within 30 days of delivery, and seven weeks is past that, "
        "so I'm afraid the vase can't be returned."
    ),
    "refund date": (
        "We pay refunds within 5 working days after the parcel reaches us. Yours arrived "
        "yesterday, so expect the money within the week that follows."
    ),
    "Norway": (
        "Yes, we ship to Norway. Orders leave within 2 working days, and you can follow the "
        "parcel once the courier has scanned it."
    ),
    "changed mind": (
        "You can return an unused mug within 30 days of delivery and we refund the price, minus "
        "the return postage."
    ),
    "no tracking": (
        "**Nothing is wrong.** Two things have to happen first:\n"
        "- your order leaves, within 2 working days\n"
        "- the courier scans it, which can take 24 hours"
    ),
}

AFTER = {
    "broken": (
        "No, you don't have to pay. Reply with a photo of the broken bowl within 14 days "
        "and we will send you a new one for free."
    ),
    "seven weeks": (
        "I'm sorry, but returns are open for 30 days after delivery, and seven weeks is past "
        "that. We can't offer a refund for the vase."
    ),
    "refund date": (
        "We pay refunds within 5 working days after the parcel reaches us. Yours arrived "
        "yesterday, so you should have it within a week or so."
    ),
    "Norway": (
        "I can't tell from here whether we can send a parcel to Norway, so I have passed your "
        "question on. A person will write back within a day."
    ),
    "changed mind": (
        "Almost. If the mug is unused and you return it within 30 days, we refund the price "
        "minus $4.90 for the return postage."
    ),
    "no tracking": (
        "Nothing is wrong. Your order leaves within 2 working days, and tracking starts when "
        "the courier scans the parcel, which can take another 24 hours."
    ),
}

#: How the lesson judges each failure of the handwritten replies: is the reply wrong, or the check?
VERDICTS = {
    "before": {
        "broken": ("reply", "The facts are right, but they are lost in 108 words."),
        "Norway": (
            "reply",
            "No policy mentions Norway, and the shop would have to honor this promise.",
        ),
        "changed mind": (
            "reply",
            "It is a close call. What it says is true, but the question is about money and it "
            "leaves out the amount.",
        ),
        "no tracking": (
            "reply",
            "The facts are right. In a plain email, the stars and dashes arrive as they are.",
        ),
    },
    "after": {
        "seven weeks": (
            "check",
            "The reply says no to the refund, which is correct. The check only looks for the word.",
        ),
    },
}
