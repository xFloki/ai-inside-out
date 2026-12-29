"""What the long tail of the die does to a text, counted on text the model writes itself.

At temperature 1 every character has a chance. This file writes with those plain
probabilities and marks each character that top-p 0.9 would have cut. Then it asks which
words exist in Shakespeare: the ones that hold a marked character, the ones that do not,
and the ones that come right after a marked word.

    uv run python -m lessons.m04_transformer.l06_generation.tail
"""

from __future__ import annotations

import re

import numpy as np

from lessons.common.seeds import make_rng
from lessons.m04_transformer.l06_generation.sampling import softmax
from lessons.m04_transformer.l06_generation.tiny_gpt import TinyGPT

TEXTS = 40
LENGTH = 300
TOP_P = 0.9
SEED = 0


def write_and_mark(
    model: TinyGPT, prompt_ids: list[int], length: int, p: float, rng: np.random.Generator
) -> tuple[str, np.ndarray]:
    """Sample at temperature 1. Returns the text and, per character, whether top-p would cut it."""
    ids = list(prompt_ids)
    in_tail = np.zeros(length, dtype=bool)
    for i in range(length):
        probs = softmax(model.logits(ids).astype(np.float64))
        token = int(rng.choice(len(probs), p=probs))
        in_tail[i] = probs[probs > probs[token]].sum() >= p  # the mass ranked above it
        ids.append(token)
    return model.decode(ids[len(prompt_ids) :]), in_tail


def word_groups(text: str, in_tail: np.ndarray, known_words: set[str]) -> dict[str, list[bool]]:
    """Sort the words of a text by whether they hold a marked character; True means a real word."""
    groups: dict[str, list[bool]] = {"with_tail": [], "without_tail": [], "after_tail": []}
    after = False
    for match in re.finditer(r"[a-z']+", text.lower()):
        if match.end() == len(text):  # cut off by the end of the text
            break
        real = match.group() in known_words
        marked = bool(in_tail[match.start() : match.end()].any())
        groups["with_tail" if marked else "without_tail"].append(real)
        if after and not marked:
            groups["after_tail"].append(real)
        after = marked
    return groups


def measure_tail(
    model: TinyGPT, prompt: str, known_words: set[str], texts: int = TEXTS, length: int = LENGTH
) -> dict:
    rng = make_rng(SEED)
    prompt_ids = model.encode(prompt)
    totals: dict[str, list[bool]] = {"with_tail": [], "without_tail": [], "after_tail": []}
    marks = []
    for _ in range(texts):
        text, in_tail = write_and_mark(model, prompt_ids, length, TOP_P, rng)
        marks.append(in_tail)
        for name, words in word_groups(text, in_tail, known_words).items():
            totals[name] += words
    return {
        "top_p": TOP_P,
        "characters": texts * length,
        "tail_rate": float(np.mean(marks)),
        "words": {
            name: {"count": len(words), "real": float(np.mean(words))}
            for name, words in totals.items()
        },
    }


def main() -> None:
    from lessons.common.data import tiny_shakespeare

    known_words = set(re.findall(r"[a-z']+", tiny_shakespeare().lower()))
    result = measure_tail(TinyGPT.load(), "ROMEO:\n", known_words)
    print(
        f"{result['tail_rate']:.1%} of {result['characters']:,} characters "
        f"would be cut by top-p {result['top_p']}"
    )
    labels = {
        "with_tail": "words that hold one",
        "without_tail": "words that hold none",
        "after_tail": "of those, right after one that does",
    }
    for name, label in labels.items():
        group = result["words"][name]
        print(f"{label:<36} {group['count']:5,}   real {group['real']:.0%}")


if __name__ == "__main__":
    main()
