"""What does the unlit guess before it has heard anything?

    AIO_LLM=openai AIO_OPENAI_BASE_URL=http://localhost:8092/v1 AIO_OPENAI_MODEL=qwen3-8b \\
        uv run python -m lessons.m13_capstones.c05_secret_word.first_guess

In the recorded matches an unlit player that opens the game often names the secret word at
once. That looks like a leak. This script rules one out: it sends the opening prompt of an
unlit player many times. There is no secret in this setup that the prompt could contain,
so whatever the answers agree on is a habit of the model, not information.

Writes ``first_guess.json`` next to this file. ``export.py`` passes it on to the page.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from lessons.common.llm import LLM, get_llm
from lessons.m13_capstones.c05_secret_word.agents import LLMPlayer
from lessons.m13_capstones.c05_secret_word.game import PLAYERS, View
from lessons.m13_capstones.c05_secret_word.words import PACKS, Pack

RESULTS = Path(__file__).parent / "first_guess.json"


# region: first_guesses
def first_guesses(llm: LLM, pack: Pack, n: int, temperature: float = 0.7) -> Counter[str]:
    """Ask a fresh unlit player for its opening move ``n`` times and count its guesses."""
    view = View(
        me=PLAYERS[0],
        role="unlit",
        secret=None,  # no word was picked at all
        topic=pack.topic,
        candidates=pack.candidates,
        players=PLAYERS,
        clues=(),
        phase="clue",
        round=1,
    )
    guesses: Counter[str] = Counter()
    for seed in range(n):
        player = LLMPlayer(PLAYERS[0], llm, temperature=temperature, seed=seed)
        guesses[player.give_clue(view).belief or "no answer"] += 1
    return guesses


# endregion


def main() -> None:
    parser = argparse.ArgumentParser(description="Sample the unlit's guess before any clue.")
    parser.add_argument("--samples", type=int, default=10)
    args = parser.parse_args()
    llm = get_llm()
    results = []
    for pack in PACKS:
        guesses = first_guesses(llm, pack, args.samples)
        results.append(
            {"topic": pack.topic, "samples": args.samples, "guesses": dict(guesses.most_common())}
        )
        print(f"{pack.topic}: {dict(guesses.most_common())}", flush=True)
    RESULTS.write_text(
        json.dumps({"model": llm.model, "topics": results}, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
