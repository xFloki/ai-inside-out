"""Three tiny programs on the same toy data: a rule, a learner and a generator.

They make the steps of the map concrete in about fifty lines. The first is AI without learning:
a person writes the rule. The second is machine learning: the program works out its own rule
from labeled examples. The third generates: it learns what the data looks like and produces
more of it. It does so with a table and no neural network, so it is still plain machine
learning; generative AI as the term is used today does the same job with a deep network.

    uv run python -m lessons.m00_start_here.l01_map_of_ai.three_programs

The messages are made up for this lesson (illustrative data).
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from itertools import pairwise

import numpy as np

from lessons.common.seeds import seed_everything

TRAIN = [
    ("win a free prize now", "spam"),
    ("free money click here now", "spam"),
    ("claim your free prize today", "spam"),
    ("click here to win money", "spam"),
    ("you win a prize click now", "spam"),
    ("claim your money now", "spam"),
    ("lunch at noon tomorrow", "ham"),
    ("see you at the meeting", "ham"),
    ("can you review my code today", "ham"),
    ("the meeting moved to noon", "ham"),
    ("are you free for lunch tomorrow", "ham"),
    ("here is the code you asked for", "ham"),
]

TEST = [
    ("free prize click now", "spam"),
    ("click to claim your money", "spam"),
    ("win a prize today", "spam"),
    ("win free money", "spam"),
    ("free lunch at the meeting", "ham"),
    ("are you free at noon", "ham"),
    ("review the code tomorrow", "ham"),
    ("see you tomorrow", "ham"),
]


# region: rule
def rule_based(message: str) -> str:
    """Program 1. A person looked at some spam and wrote down a rule."""
    return "spam" if "free" in message.split() else "ham"


# endregion


# region: learned
def learn_word_scores(examples: list[tuple[str, str]]) -> dict[str, float]:
    """Program 2, training. Count each word in spam and in ham ("ham" is the usual
    name for a message that is not spam) and turn the counts into a score.

    A positive score means the word shows up more in spam. Nobody tells the program
    which words matter: the scores come out of the examples. Adding 1 to every count
    keeps a word seen on one side only from getting an infinite score.
    """
    counts = {"spam": Counter(), "ham": Counter()}
    for message, label in examples:
        counts[label].update(message.split())
    vocabulary = set(counts["spam"]) | set(counts["ham"])
    totals = {
        label: sum(counts[label].values()) + len(vocabulary)  # words seen, plus the 1s
        for label in counts
    }
    return {
        word: math.log((counts["spam"][word] + 1) / totals["spam"])
        - math.log((counts["ham"][word] + 1) / totals["ham"])
        for word in sorted(vocabulary)
    }


def learned(message: str, word_scores: dict[str, float]) -> str:
    """Program 2, prediction. Add up the scores of the words. Unknown words count 0.

    Naive Bayes would also add log(spam messages / ham messages). That is 0 here,
    because the examples hold as many of one as of the other.
    """
    total = sum(word_scores.get(word, 0.0) for word in message.split())
    return "spam" if total > 0 else "ham"


# endregion


# region: generator
def learn_next_words(messages: list[str]) -> dict[str, list[str]]:
    """Program 3, training. For every word, remember each word that followed it."""
    next_words = defaultdict(list)
    for message in messages:
        words = ["<start>", *message.split(), "<end>"]
        for current, following in pairwise(words):  # every pair of neighbors
            next_words[current].append(following)
    return dict(next_words)


def generate(
    next_words: dict[str, list[str]], rng: np.random.Generator, max_words: int = 12
) -> str:
    """Program 3, generation. Keep picking a word that followed the last one."""
    word, output = "<start>", []
    while len(output) < max_words:
        word = str(rng.choice(next_words[word]))
        if word == "<end>":
            break
        output.append(word)
    return " ".join(output)


# endregion


def accuracy(predict, examples: list[tuple[str, str]]) -> float:
    return sum(predict(message) == label for message, label in examples) / len(examples)


def main() -> None:
    rng = seed_everything(0)

    print("1. A rule written by hand: spam if the message contains 'free'")
    print(f"   accuracy on new messages: {accuracy(rule_based, TEST):.0%}")

    word_scores = learn_word_scores(TRAIN)
    strongest = sorted(word_scores, key=word_scores.get)
    print("\n2. A rule learned from 12 labeled examples")
    print(f"   most ham-like words:  {', '.join(strongest[:4])}")
    print(f"   most spam-like words: {', '.join(reversed(strongest[-4:]))}")
    print(f"   score of 'free': {word_scores['free']:+.2f}")
    learned_accuracy = accuracy(lambda message: learned(message, word_scores), TEST)
    print(f"   accuracy on new messages: {learned_accuracy:.0%}")

    next_words = learn_next_words([message for message, label in TRAIN if label == "spam"])
    print("\n3. A generator that learned which word follows which in the spam examples")
    for _ in range(4):
        print(f"   {generate(next_words, rng)}")


if __name__ == "__main__":
    main()
