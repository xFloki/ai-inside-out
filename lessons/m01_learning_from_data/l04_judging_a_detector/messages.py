"""The data: 5,128 different real text messages (5,572 with copies), some of them spam, and a detector to judge.

    uv run python -m lessons.m01_learning_from_data.l04_judging_a_detector.messages

The SMS Spam Collection (Almeida, Hidalgo and Yamakami, 2011, CC BY 4.0) is downloaded once, about
half a megabyte. The detector is the logistic regression of lesson 2, reading which words appear.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass

import numpy as np

from lessons.common.data import fetch
from lessons.common.seeds import make_rng

REVISION = "93ffab6fa47849295146c709e341d169746582f3"
URL = (
    "https://huggingface.co/datasets/codesignal/sms-spam-collection/resolve/"
    f"{REVISION}/sms-spam-collection.csv"
)
SHA256 = "02036afebc8c1b3e034f9dded2dbb15974048aa5e733f564b7b9991e70fa8b97"
SEED = 0


@dataclass
class Part:
    """Some messages, and whether each one is spam (1) or a real message (0)."""

    texts: list[str]
    is_spam: np.ndarray


def load_messages() -> Part:
    """Every message once. Copies would sit in training and test at the same time."""
    path = fetch(URL, "sms_spam_collection.csv", sha256=SHA256)
    seen: dict[str, tuple[str, int]] = {}
    with path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            key = re.sub(r"\W+", " ", row["message"].lower()).strip()
            seen.setdefault(key, (row["message"], int(row["label"] == "spam")))
    texts, labels = zip(*seen.values(), strict=True)
    return Part(list(texts), np.array(labels))


def split(messages: Part, seed: int = SEED) -> tuple[Part, Part, Part]:
    """Half to train on, a quarter to choose the threshold on, a quarter for the final test."""
    order = make_rng(seed).permutation(len(messages.texts))
    half, three_quarters = len(order) // 2, 3 * len(order) // 4
    train, val, test = (
        Part([messages.texts[i] for i in rows], messages.is_spam[rows])
        for rows in np.split(order, [half, three_quarters])
    )
    return train, val, test


# region: detector
class WordDetector:
    """Which words are in the message, then logistic regression. Returns p(spam)."""

    def __init__(self, train: Part) -> None:
        from sklearn.feature_extraction.text import CountVectorizer
        from sklearn.linear_model import LogisticRegression

        self.words = CountVectorizer(binary=True, min_df=2)
        table = self.words.fit_transform(train.texts)
        self.model = LogisticRegression(max_iter=1000).fit(table, train.is_spam)

    def __call__(self, texts: list[str]) -> np.ndarray:
        return self.model.predict_proba(self.words.transform(texts))[:, 1]


# endregion


def count_digits(texts: list[str]) -> np.ndarray:
    """A detector without any training: spam is full of prices and phone numbers."""
    return np.array([sum(c.isdigit() for c in text) for text in texts], dtype=float)


def main() -> None:
    messages = load_messages()
    print(f"{len(messages.texts)} different messages, {messages.is_spam.mean():.1%} spam")
    for name, part in zip(("train", "validation", "test"), split(messages), strict=True):
        print(f"{name:11s} {len(part.texts):5d} messages, {part.is_spam.sum():3d} spam")


if __name__ == "__main__":
    main()
