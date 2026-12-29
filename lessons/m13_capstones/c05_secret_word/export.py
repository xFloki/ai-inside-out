"""Write the data the lesson page shows.

    uv run python -m lessons.m13_capstones.c05_secret_word.export

Three files land in ``web/public/data/m13_capstones/c05_secret_word/``:

* ``matches.json``: recorded matches between language-model players, turn by turn, with
  every player's complete context. Read from ``recordings/``; no model is called here.
* ``stats.json``: outcomes over all recordings, outcomes of the association bots over
  800 deals, and how those change with the bots' caution.
* ``live.json``: the word packs and association strengths the page needs to run the
  bots in the browser when you take a seat.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from lessons.common.data import lesson_id_of
from lessons.common.export import write_json
from lessons.common.seeds import make_rng, seed_everything
from lessons.m13_capstones.c05_secret_word import associations
from lessons.m13_capstones.c05_secret_word.bots import (
    BELIEF_TEMPERATURE,
    CAUTION,
    AssociationBot,
    make_bots,
)
from lessons.m13_capstones.c05_secret_word.first_guess import RESULTS as FIRST_GUESS
from lessons.m13_capstones.c05_secret_word.game import PLAYERS, ROUNDS, deal, play_match
from lessons.m13_capstones.c05_secret_word.record import LEAKY, RECORDINGS
from lessons.m13_capstones.c05_secret_word.words import PACKS

LESSON = lesson_id_of(__file__)  # "m13_capstones/c05_secret_word"
SEED = 0
BOT_DEALS = 800
CAUTION_SWEEP = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
OUTCOMES = ("lit_win", "unlit_steal", "unlit_escape")

#: Recordings shown in full on the page, in this order. The first one opens the lesson.
SHOWCASE: tuple[str, ...] = (
    "match_000",  # pan: the unlit opens with the guess it nearly always makes
    "match_003",  # wolf: Tock says who knows the word, then votes for them
    "match_004",  # farm: caught, and guesses it
    "match_001",  # thunder: caught, and guesses wrong
    "match_011",  # elephant: caught, and guesses it
    "match_015",  # words from this course
)
MAX_SHOWN = 6


def load_recordings(folder: Path = RECORDINGS) -> list[dict[str, Any]]:
    paths = sorted(folder.glob("match_*.json"))
    return [json.loads(path.read_text(encoding="utf-8")) for path in paths]


def build_matches(recordings: list[dict[str, Any]]) -> dict[str, Any]:
    """Payload of ``matches.json``: the showcased recordings, unchanged."""
    by_id = {record["id"]: record for record in recordings}
    shown = [by_id[i] for i in SHOWCASE] if SHOWCASE else recordings[:MAX_SHOWN]
    return {
        "model": recordings[0]["model"] if recordings else None,
        "players": list(PLAYERS),
        "rounds": ROUNDS,
        "matches": shown,
    }


def _rates(counts: Counter) -> dict[str, float]:
    total = sum(counts.values())
    return {outcome: counts[outcome] / total if total else 0.0 for outcome in OUTCOMES}


def llm_stats(recordings: list[dict[str, Any]]) -> dict[str, Any]:
    """What the recorded language-model matches add up to."""
    outcomes = Counter(record["outcome"] for record in recordings)
    turns = [turn for record in recordings for turn in record["turns"]]
    lit_votes = [
        (voter, target, record["setup"]["unlit"])
        for record in recordings
        for voter, target in record["votes"].items()
        if voter != record["setup"]["unlit"]
    ]
    # The unlit's private guess when it gives its second clue: had it worked the word out?
    second = [
        turn.get("belief") == record["setup"]["secret"]
        for record in recordings
        for turn in record["turns"]
        if turn["phase"] == "clue"
        and turn["round"] == ROUNDS
        and turn["player"] == record["setup"]["unlit"]
    ]
    return {
        "matches": len(recordings),
        "model": recordings[0]["model"] if recordings else None,
        "temperature": recordings[0]["temperature"] if recordings else None,
        "outcomes": {outcome: outcomes[outcome] for outcome in OUTCOMES},
        "rates": _rates(outcomes),
        "lit_votes": len(lit_votes),
        "lit_votes_on_unlit": sum(target == unlit for _, target, unlit in lit_votes),
        "unlit_knew_by_round_2": sum(second),
        "unlit_second_clues": len(second),
        "rejected_answers": sum(len(turn["rejected"]) for turn in turns),
        "forfeited_turns": sum(turn["forfeited"] for turn in turns),
        "model_calls": sum(len(turn["rejected"]) + 1 for turn in turns),
        "mean_seconds_per_match": float(np.mean([r["seconds"] for r in recordings]))
        if recordings
        else 0.0,
        "max_input_tokens": max((turn["input_tokens"] for turn in turns), default=0),
    }


def bot_outcomes(strength: dict[str, np.ndarray], caution: float | None = None) -> Counter:
    """Outcomes of the association bots over ``BOT_DEALS`` seeded deals.

    ``caution=None`` uses each character's own caution; a number gives it to everyone.
    """
    counts: Counter = Counter()
    for seed in range(BOT_DEALS):
        pack = PACKS[seed % len(PACKS)]
        setup = deal(make_rng(seed), pack.topic, pack.candidates)
        if caution is None:
            bots = make_bots(setup, pack, strength[pack.topic])
        else:
            bots = {
                name: AssociationBot(name, pack, strength[pack.topic], caution)
                for name in setup.players
            }
        counts[play_match(setup, bots).outcome] += 1
    return counts


def build_stats(
    recordings: list[dict[str, Any]], leaky: list[dict[str, Any]], strength: dict[str, np.ndarray]
) -> dict:
    """Payload of ``stats.json``."""
    same_deals = {record["seed"] for record in leaky}
    return {
        "llm": llm_stats(recordings),
        # What the unlit answers before any clue, from first_guess.py.
        "first_guess": json.loads(FIRST_GUESS.read_text(encoding="utf-8")),
        # The leak experiment: the same deals with and without private notes forwarded to all.
        "leak": {
            "isolated": llm_stats([r for r in recordings if r["seed"] in same_deals]),
            "leaky": llm_stats(leaky),
        },
        "bots": {"deals": BOT_DEALS, "rates": _rates(bot_outcomes(strength))},
        "caution_sweep": [
            {"caution": caution, **_rates(bot_outcomes(strength, caution))}
            for caution in CAUTION_SWEEP
        ],
    }


def reference_matches(strength: dict[str, np.ndarray], n: int = 24) -> list[dict[str, Any]]:
    """Bot matches the browser port must reproduce move by move (web tests check it)."""
    matches = []
    for seed in range(n):
        pack = PACKS[seed % len(PACKS)]
        setup = deal(make_rng(seed), pack.topic, pack.candidates)
        match = play_match(setup, make_bots(setup, pack, strength[pack.topic]))
        matches.append(
            {
                "topic": setup.topic,
                "secret": setup.secret,
                "unlit": setup.unlit,
                "first": setup.first,
                "clues": [clue.word for clue in match.clues],
                "votes": match.votes,
                "final_guess": match.final_guess,
                "outcome": match.outcome,
            }
        )
    return matches


def build_live(strength: dict[str, np.ndarray]) -> dict[str, Any]:
    """Payload of ``live.json``: everything the browser needs to run the bots."""
    return {
        "embedding_model": associations.MODEL,
        "belief_temperature": BELIEF_TEMPERATURE,
        "caution": CAUTION,
        "players": list(PLAYERS),
        "rounds": ROUNDS,
        "packs": [
            {
                "topic": pack.topic,
                "candidates": list(pack.candidates),
                "clues": list(pack.clues),
                "strength": strength[pack.topic],  # (n_clues, n_candidates)
            }
            for pack in PACKS
        ],
        "reference": reference_matches(strength),
    }


def main() -> None:
    seed_everything(SEED)
    recordings = load_recordings()
    strength = associations.load()
    payloads = [
        ("matches", build_matches(recordings)),
        ("stats", build_stats(recordings, load_recordings(LEAKY), strength)),
        ("live", build_live(strength)),
    ]
    for name, payload in payloads:
        path = write_json(LESSON, name, payload, seed=SEED, digits=4)
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
