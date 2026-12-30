"""The blacksmith: a tiny language model that answers customers, and the goal we have for it.

A customer asks for one of four items. The model writes a reply word by word. What we want
from a reply can be checked by a program: `is_good_reply`.

    uv run python -m lessons.m10_reinforcement_learning.l04_write_a_reward.blacksmith
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np

from lessons.common.seeds import seed_everything

PRICES = {"sword": "30", "shield": "20", "helmet": "15", "dagger": "10"}
CUSTOMERS = list(PRICES)  # what the customer asks for
END = "<end>"
MAX_WORDS = 12

GREETINGS = ["", "welcome friend ,", "hello traveler ,", "ah , a customer ."]
OFFERS = [
    "the {item} costs {price} gold",
    "a fine {item} for {price} gold",
    "this strong {item} costs only {price} gold",
]
ENDINGS = [".", ". thank you .", ". take care ."]


def write_letters(n: int, rng: np.random.Generator) -> list[tuple[str, list[str]]]:
    """The replies the model learns to write from. In half of them the price is out of date."""
    letters = []
    for _ in range(n):
        item = str(rng.choice(CUSTOMERS))
        price = PRICES[item] if rng.random() < 0.5 else str(rng.choice(list(PRICES.values())))
        parts = [
            str(rng.choice(GREETINGS)),
            str(rng.choice(OFFERS)).format(item=item, price=price),
            str(rng.choice(ENDINGS)),
        ]
        words = " ".join(parts).split()
        if len(words) < MAX_WORDS:
            letters.append((item, [*words, END]))
    return letters


def all_words() -> list[str]:
    text = " ".join([*GREETINGS, *OFFERS, *ENDINGS]).split()
    words = {w for w in text if not w.startswith("{")} | set(PRICES) | set(PRICES.values())
    return [END, *sorted(words)]


VOCAB = all_words()
WORD_ID = {word: i for i, word in enumerate(VOCAB)}
START = len(VOCAB)  # the "previous word" of the first word


def known_pairs() -> set[tuple[str, str]]:
    """Every pair of neighbors that can occur in a letter: the grammar of the smithy."""
    pairs = set()
    for greeting, offer, ending in itertools.product(GREETINGS, OFFERS, ENDINGS):
        for item, price in itertools.product(PRICES, PRICES.values()):
            words = f"{greeting} {offer.format(item=item, price=price)} {ending}".split()
            pairs |= set(itertools.pairwise(words))
    return pairs


PAIRS = known_pairs()


# region: goal
def is_good_reply(words: list[str], finished: bool, customer: str) -> bool:
    """What we really want: a finished sentence that offers the right item at the right price."""
    return (
        finished
        and words[-1:] == ["."]
        and all(pair in PAIRS for pair in itertools.pairwise(words))
        and [w for w in words if w in PRICES] == [customer]
        and [w for w in words if w in PRICES.values()] == [PRICES[customer]]
    )


# endregion


# region: model
@dataclass
class Policy:
    """Next-word logits: the sum of a row for the last word, the customer and the place."""

    last: np.ndarray  # (words + 1, words)
    customer: np.ndarray  # (customers, words)
    place: np.ndarray  # (MAX_WORDS, words)

    def logits(self, last: np.ndarray, customer: np.ndarray, place: np.ndarray) -> np.ndarray:
        return self.last[last] + self.customer[customer] + self.place[place]


# endregion


def tables(policy: Policy) -> list[np.ndarray]:
    return [policy.last, policy.customer, policy.place]


def new_policy() -> Policy:
    n = len(VOCAB)
    return Policy(np.zeros((n + 1, n)), np.zeros((len(CUSTOMERS), n)), np.zeros((MAX_WORDS, n)))


def copy_policy(policy: Policy) -> Policy:
    return Policy(*(table.copy() for table in tables(policy)))


def log_softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=-1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=-1, keepdims=True))


@dataclass
class Samples:
    """Replies as arrays. Every row is one word that was chosen, with what the model saw."""

    reply: np.ndarray  # which reply the word belongs to
    last: np.ndarray
    customer: np.ndarray
    place: np.ndarray
    word: np.ndarray
    replies: list[tuple[str, list[str], bool]]  # customer, words, finished


def push(policy: Policy, s: Samples, weight: np.ndarray) -> list[np.ndarray]:
    """The sum over all words of weight * gradient of log p(word)."""
    p = np.exp(log_softmax(policy.logits(s.last, s.customer, s.place)))
    g = -p * weight[:, None]
    g[np.arange(len(s.word)), s.word] += weight
    grads = [np.zeros_like(table) for table in tables(policy)]
    for grad, index in zip(grads, (s.last, s.customer, s.place), strict=True):
        np.add.at(grad, index, g)
    return grads


def as_samples(letters: list[tuple[str, list[str]]]) -> Samples:
    rows, replies = [], []
    for r, (item, words) in enumerate(letters):
        last = START
        for t, word in enumerate(words):
            rows.append((r, last, CUSTOMERS.index(item), t, WORD_ID[word]))
            last = WORD_ID[word]
        finished = words[-1] == END
        replies.append((item, words[:-1] if finished else words, finished))
    return Samples(*np.array(rows).T, replies)


def pretrain(seed: int = 0, letters: int = 600, steps: int = 400, lr: float = 4.0) -> Policy:
    """Fit the tables to the old letters by gradient ascent on the log-probability."""
    data = as_samples(write_letters(letters, seed_everything(seed)))
    policy = new_policy()
    weight = np.full(len(data.word), 1 / len(data.word))
    for _ in range(steps):
        for table, grad in zip(tables(policy), push(policy, data, weight), strict=True):
            table += lr * grad
    return policy


# region: write
def write(policy: Policy, customers: list[str], rng: np.random.Generator) -> Samples:
    """Write one reply per customer, all at once, one random word at a time."""
    n = len(customers)
    who = np.array([CUSTOMERS.index(c) for c in customers])
    last = np.full(n, START)
    words = np.zeros((n, MAX_WORDS), dtype=int)
    for t in range(MAX_WORDS):
        p = np.exp(log_softmax(policy.logits(last, who, np.full(n, t))))
        last = (p.cumsum(axis=1) < rng.random(n)[:, None]).sum(axis=1).clip(max=len(VOCAB) - 1)
        words[:, t] = last
    texts = []
    for row in words:
        stop = np.flatnonzero(row == 0)
        texts.append([VOCAB[w] for w in (row[: stop[0] + 1] if len(stop) else row)])
    return as_samples(list(zip(customers, texts, strict=True)))


# endregion


def good_share(replies: list[tuple[str, list[str], bool]]) -> float:
    return float(np.mean([is_good_reply(words, done, item) for item, words, done in replies]))


def main() -> None:
    policy = pretrain()
    n = sum(table.size for table in tables(policy))
    print(f"{len(VOCAB)} words, {n:,} parameters")
    s = write(policy, CUSTOMERS * 500, seed_everything(1))
    print(f"good replies before any reward: {good_share(s.replies):.1%}")
    for item, words, done in s.replies[:8]:
        mark = "good" if is_good_reply(words, done, item) else "    "
        print(f"  {mark}  {item:7s} {' '.join(words)}")


if __name__ == "__main__":
    main()
