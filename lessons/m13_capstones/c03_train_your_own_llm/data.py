"""Step 1: from a raw file to clean stories, split into training and validation.

    uv run python -m lessons.m13_capstones.c03_train_your_own_llm.data

The corpus is the 19 MB validation file of TinyStories (Eldan and Li, 2023): about 22,000 short
stories written by GPT-3.5 and GPT-4 with the vocabulary of a small child. The full training file
is a hundred times larger; this one is enough for a model a laptop can train in about an hour.
"""

from __future__ import annotations

from dataclasses import dataclass

from lessons.common.data import fetch
from lessons.common.seeds import make_rng

REVISION = "f54c09fd23315a6f9c86f9dc80f725de7d8f9c64"
URL = (
    "https://huggingface.co/datasets/roneneldan/TinyStories/resolve/"
    f"{REVISION}/TinyStories-valid.txt"
)
SHA256 = "94e431816c4cce81ff71e4408ff8d3bda9a42e8d2663986697c3954288cb38b4"
SEPARATOR = "<|endoftext|>"
MIN_CHARS = 100
N_VAL = 1000
SEED = 0

# Typographic characters and the plain ones that replace them.
PLAIN = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "…": "..."})


@dataclass
class Corpus:
    train: list[str]
    val: list[str]
    report: dict[str, int]  # how many stories each cleaning rule removed


# region: clean
def clean(raw: str) -> tuple[list[str], dict[str, int]]:
    """Split the file into stories and drop the ones that would teach the wrong thing."""
    stories, seen = [], set()
    report = {"raw": 0, "too_short": 0, "odd_characters": 0, "duplicates": 0}
    for piece in raw.split(SEPARATOR):
        story = "\n".join(line.strip() for line in piece.translate(PLAIN).split("\n"))
        story = story.strip()
        report["raw"] += 1
        if len(story) < MIN_CHARS:
            report["too_short"] += 1
        elif not story.isascii():  # broken encodings and the odd word in another alphabet
            report["odd_characters"] += 1
        elif story in seen:
            report["duplicates"] += 1
        else:
            seen.add(story)
            stories.append(story)
    report["kept"] = len(stories)
    return stories, report


# endregion


# region: split
def split(stories: list[str], n_val: int = N_VAL) -> tuple[list[str], list[str]]:
    """Hold back whole stories. Cutting one in half would put its ending in the exam."""
    if n_val >= len(stories) / 2:
        raise ValueError(f"{len(stories)} texts are too few to hold back {n_val}: lower N_VAL")
    order = make_rng(SEED).permutation(len(stories))
    return [stories[i] for i in order[n_val:]], [stories[i] for i in order[:n_val]]


# endregion


def load_corpus() -> Corpus:
    raw = fetch(URL, "tinystories_valid.txt", sha256=SHA256).read_text(encoding="utf-8")
    stories, report = clean(raw)
    train, val = split(stories)
    return Corpus(train, val, report)


def main() -> None:
    corpus = load_corpus()
    for name, count in corpus.report.items():
        print(f"{name:15s} {count:7,}")
    print(f"training stories   {len(corpus.train):,} ({sum(map(len, corpus.train)):,} characters)")
    print(f"validation stories {len(corpus.val):,}")
    print("\n" + corpus.train[0][:300])


if __name__ == "__main__":
    main()
