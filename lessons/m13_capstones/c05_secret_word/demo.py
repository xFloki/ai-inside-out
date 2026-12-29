"""Watch one match of Unlit in the terminal.

    uv run python -m lessons.m13_capstones.c05_secret_word.demo            # association bots
    uv run python -m lessons.m13_capstones.c05_secret_word.demo --seed 5
    AIO_LLM=local uv run python -m lessons.m13_capstones.c05_secret_word.demo   # a real model

With ``AIO_LLM`` unset the four players are association bots, which need no model.
With ``AIO_LLM=local``, ``openai`` or ``anthropic`` every player is that language model,
each with its own context. Private notes are printed in brackets: the other players
never see them.
"""

from __future__ import annotations

import argparse
import os

from lessons.common.llm import get_llm
from lessons.common.seeds import make_rng
from lessons.m13_capstones.c05_secret_word import associations
from lessons.m13_capstones.c05_secret_word.agents import LLMPlayer
from lessons.m13_capstones.c05_secret_word.bots import make_bots
from lessons.m13_capstones.c05_secret_word.game import Match, deal, play_match
from lessons.m13_capstones.c05_secret_word.words import PACKS

ENDINGS = {
    "lit_win": "The unlit is caught and guesses wrong. The lit win.",
    "unlit_steal": "The unlit is caught, but guesses the word. The unlit wins.",
    "unlit_escape": "The vote misses the unlit. The unlit wins.",
}


def print_match(match: Match) -> None:
    setup = match.setup
    print(f"Topic: {setup.topic}. On the table: {', '.join(setup.candidates)}")
    print(f"The Keeper knows: secret word = {setup.secret}, unlit = {setup.unlit}\n")
    for turn in match.turns:
        move = turn.move
        for refused, why in turn.rejected:
            said = refused.clue or refused.vote or refused.guess
            print(f"  {turn.player:<8} (refused) {said!r}: {why}")
        said = {"clue": move.clue, "vote": f"votes {move.vote}", "guess": f"guesses {move.guess}"}
        private = move.note
        if move.belief:
            private += f" I think it is {move.belief}."
        if move.suspect:
            private += f" I suspect {move.suspect}."
        role = "unlit" if turn.player == setup.unlit else "lit"
        print(f"  {turn.player:<8} {role:<5} {said[turn.phase]:<16} [{private.strip()}]")
        if turn.phase == "clue" and turn.player == setup.order[-1]:
            print()
    print(f"\nVotes: {match.tally()}")
    print(ENDINGS[match.outcome])


def main() -> None:
    parser = argparse.ArgumentParser(description="Play one match of Unlit.")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    pack = PACKS[args.seed % len(PACKS)]
    setup = deal(make_rng(args.seed), pack.topic, pack.candidates)
    if os.environ.get("AIO_LLM", "scripted") == "scripted":
        players = make_bots(setup, pack, associations.load()[pack.topic])
    else:
        llm = get_llm()
        players = {name: LLMPlayer(name, llm, seed=args.seed) for name in setup.players}
    print_match(play_match(setup, players))


if __name__ == "__main__":
    main()
