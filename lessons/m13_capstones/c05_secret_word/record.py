"""Play matches with a real language model and save them as recordings.

    AIO_LLM=openai AIO_OPENAI_BASE_URL=http://localhost:8091/v1 AIO_OPENAI_MODEL=qwen3-4b \\
        uv run python -m lessons.m13_capstones.c05_secret_word.record --matches 24

Any backend of ``lessons.common.llm`` works (``AIO_LLM=local`` runs Qwen3-0.6B through
``transformers``, which plays noticeably worse). A recording is a JSON file under
``recordings/``. It holds the setup, every turn, and the complete context of every
player, so the page can show exactly what each agent had read when it answered.
``export.py`` turns the committed recordings into the data the site loads; it never
calls a model.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from lessons.common.llm import LLM, get_llm
from lessons.common.seeds import make_rng
from lessons.m13_capstones.c05_secret_word.agents import LLMPlayer, leak
from lessons.m13_capstones.c05_secret_word.game import Match, Move, deal, play_match
from lessons.m13_capstones.c05_secret_word.words import PACKS

RECORDINGS = Path(__file__).parent / "recordings"
LEAKY = Path(__file__).parent / "recordings_leaky"  # same deals, private notes forwarded to all


def _move(move: Move) -> dict[str, Any]:
    out = {
        "note": move.note,
        "suspect": move.suspect,
        "belief": move.belief,
        "clue": move.clue,
        "vote": move.vote,
        "guess": move.guess,
    }
    return {key: value for key, value in out.items() if value not in (None, "")}


# region: to_record
def to_record(match: Match, players: dict[str, LLMPlayer]) -> dict[str, Any]:
    """A match as plain JSON: the setup, the turns, and each player's whole context."""
    setup = match.setup
    next_call = dict.fromkeys(players, 0)
    turns = []
    for turn in match.turns:
        player = players[turn.player]
        # A turn used one model call per attempt. Its context is what the last call read.
        first = next_call[turn.player]
        next_call[turn.player] = last = first + len(turn.rejected) + (0 if turn.forfeited else 1)
        calls = player.calls[first:last]
        turns.append(
            {
                "player": turn.player,
                "phase": turn.phase,
                "round": turn.round,
                **_move(turn.move),
                "rejected": [{**_move(m), "why": why} for m, why in turn.rejected],
                "forfeited": turn.forfeited,
                "context": calls[-1].n_messages,  # the model read messages[:context]
                "input_tokens": calls[-1].input_tokens,
                "output_tokens": sum(call.output_tokens for call in calls),
                "seconds": round(sum(call.seconds for call in calls), 2),
            }
        )
    return {
        "setup": {
            "topic": setup.topic,
            "candidates": list(setup.candidates),
            "secret": setup.secret,
            "players": list(setup.players),
            "unlit": setup.unlit,
            "order": list(setup.order),
        },
        "turns": turns,
        "contexts": {
            name: [message.to_dict() for message in player.messages]
            for name, player in players.items()
        },
        "votes": match.votes,
        "tally": match.tally(),
        "caught": match.caught,
        "final_guess": match.final_guess,
        "outcome": match.outcome,
    }


# endregion


def record_match(llm: LLM, seed: int, temperature: float, *, leaky: bool = False) -> dict[str, Any]:
    """Deal and play one match. The seed fixes the deal and, where the backend allows, the sampling."""
    rng = make_rng(seed)
    pack = PACKS[seed % len(PACKS)]
    setup = deal(rng, pack.topic, pack.candidates)
    players = {
        name: LLMPlayer(name, llm, temperature=temperature, seed=1000 * seed + 100 * seat)
        for seat, name in enumerate(setup.players)
    }
    if leaky:
        leak(players)
    started = time.perf_counter()
    match = play_match(setup, players)
    record = to_record(match, players)
    record["id"] = f"match_{seed:03d}"
    record["seed"] = seed
    record["leaky"] = leaky
    record["model"] = llm.model
    record["temperature"] = temperature
    record["seconds"] = round(time.perf_counter() - started, 1)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--matches", type=int, default=8, help="how many matches to play")
    parser.add_argument("--start", type=int, default=0, help="seed of the first match")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--leaky", action="store_true", help="forward private notes to everyone")
    args = parser.parse_args()

    llm = get_llm()
    args.out = args.out or (LEAKY if args.leaky else RECORDINGS)
    args.out.mkdir(parents=True, exist_ok=True)
    for seed in range(args.start, args.start + args.matches):
        path = args.out / f"match_{seed:03d}.json"
        if path.exists():
            print(f"{path.name}: already recorded, skipping")
            continue
        record = record_match(llm, seed, args.temperature, leaky=args.leaky)
        path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        setup = record["setup"]
        print(
            f"{path.name}: {setup['topic']!r}, secret {setup['secret']!r}, unlit {setup['unlit']}"
            f" -> {record['outcome']} in {record['seconds']} s",
            flush=True,
        )


if __name__ == "__main__":
    main()
