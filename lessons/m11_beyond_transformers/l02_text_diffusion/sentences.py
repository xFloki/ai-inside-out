"""The toy language of this lesson: one-line reports from a fantasy video game.

Every sentence follows one of four patterns, and each pattern has two words that must agree
even though they are far apart (a red key opens a red door, one dragon *guards*, two dragons
*guard*). Because the language is small, we can list every correct sentence, and so measure
exactly how often a model writes one.

    uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.sentences
"""

from __future__ import annotations

from itertools import product

import numpy as np

LENGTH = 44  # every sentence is padded with spaces to this many characters
ALPHABET = " .abcdefghijklmnopqrstuvwxyz"
MASK = len(ALPHABET)  # id of the extra "still hidden" token
VOCAB = len(ALPHABET) + 1

COLORS = ("red", "blue", "green", "golden", "silver")
LOCKS = ("door", "chest", "gate", "tower")
HEROES = ("knight", "wizard", "archer", "thief", "healer")
MOODS = ("brave", "tired", "lucky", "hungry", "sleepy")
SPELLS = (("fire", "ice"), ("ice", "fire"), ("light", "shadow"), ("water", "lava"))
BEASTS = ("golem", "dragon", "wolf", "spider")
GUARDS = ("goblin", "troll", "ghost", "dragon")
COUNTS = ("two", "three", "seven")
PLACES = ("bridge", "castle", "market", "treasure", "exit")


# region: language
def all_sentences() -> list[str]:
    """Every correct sentence. In each pattern, two distant words have to match."""
    keys = [
        f"the {mood} {hero} has the {color} key."
        for mood, hero, color in product(MOODS, HEROES, COLORS)
    ]
    locks = [f"the {color} key opens the {color} {lock}." for color, lock in product(COLORS, LOCKS)]
    fights = [
        f"the {hero} casts {spell} on the {weak} {beast}."
        for hero, (spell, weak), beast in product(HEROES, SPELLS, BEASTS)
    ]
    one = [f"one {guard} guards the {place}." for guard, place in product(GUARDS, PLACES)]
    many = [
        f"{count} {guard}s guard the {place}."
        for count, guard, place in product(COUNTS, GUARDS, PLACES)
    ]
    return keys + locks + fights + one + many


# endregion


def encode(text: str) -> np.ndarray:
    """Characters to ids, padded with spaces to LENGTH. '#' stands for a hidden character."""
    ids = [MASK if ch == "#" else ALPHABET.index(ch) for ch in text.ljust(LENGTH)]
    return np.array(ids, dtype=np.int64)


def decode(ids: np.ndarray) -> str:
    return "".join("#" if i == MASK else ALPHABET[i] for i in ids)


def patterns() -> list[list[str]]:
    """The sentences grouped by pattern, so that training can show each pattern equally often."""
    groups: dict[str, list[str]] = {"has": [], "opens": [], "casts": [], "guard": []}
    for sentence in all_sentences():
        groups[next(word for word in groups if f" {word}" in sentence)].append(sentence)
    return list(groups.values())


if __name__ == "__main__":
    for group in patterns():
        print(f"{len(group):4d} like: {group[0]}")
    print(f"{len(all_sentences()):4d} correct sentences in total")
