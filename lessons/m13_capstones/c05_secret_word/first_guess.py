"""What does the unlit guess before it has heard anything?

    AIO_LLM=openai AIO_OPENAI_BASE_URL=http://localhost:8092/v1 AIO_OPENAI_MODEL=qwen3-8b \\
        uv run python -m lessons.m13_capstones.c05_secret_word.first_guess

In the recorded matches an unlit player that opens the game often names the secret word at
once. That looks like a leak. This script rules one out: it sends the opening prompt of an
unlit player many times. There is no secret in this setup that the prompt could contain,
so whatever the answers agree on is a habit of the model, not information.

It then asks again with the eight words in a new random order each time. If the habit were
a taste for certain words, the order would not matter.

Writes ``first_guess.json`` next to this file. ``export.py`` passes it on to the page.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from lessons.common.llm import LLM, get_llm
from lessons.common.seeds import make_rng
from lessons.m13_capstones.c05_secret_word.agents import LLMPlayer
from lessons.m13_capstones.c05_secret_word.game import PLAYERS, View
from lessons.m13_capstones.c05_secret_word.words import PACKS, Pack

RESULTS = Path(__file__).parent / "first_guess.json"


# region: first_guesses
def first_guesses(llm: LLM, pack: Pack, n: int, shuffle: bool = False) -> Counter[str]:
    """Ask a fresh unlit player for its opening move ``n`` times and count its guesses."""
    guesses: Counter[str] = Counter()
    for seed in range(n):
        words = pack.candidates
        if shuffle:
            words = tuple(words[i] for i in make_rng(seed).permutation(len(words)))
        view = View(
            me=PLAYERS[0],
            role="unlit",
            secret=None,  # no word was picked at all
            topic=pack.topic,
            candidates=words,
            players=PLAYERS,
            clues=(),
            phase="clue",
            round=1,
        )
        move = LLMPlayer(PLAYERS[0], llm, seed=seed).give_clue(view)
        guesses[move.belief or "no answer"] += 1
    return guesses


# endregion


def sample_topic(llm: LLM, pack: Pack, n: int) -> dict[str, Any]:
    return {
        "topic": pack.topic,
        "samples": n,
        "guesses": dict(first_guesses(llm, pack, n).most_common()),
        "shuffled": dict(first_guesses(llm, pack, n, shuffle=True).most_common()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Sample the unlit's guess before any clue.")
    parser.add_argument("--samples", type=int, default=10)
    parser.add_argument("--workers", type=int, default=4, help="topics asked at the same time")
    args = parser.parse_args()
    llm = get_llm()
    with ThreadPoolExecutor(args.workers) as pool:
        topics = []
        for topic in pool.map(lambda pack: sample_topic(llm, pack, args.samples), PACKS):
            print(topic, flush=True)
            topics.append(topic)
    RESULTS.write_text(
        json.dumps({"model": llm.model, "topics": topics}, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
