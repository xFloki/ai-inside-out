"""Tests for Unlit: the rules, the information each player gets, and the two kinds of player."""

from __future__ import annotations

import json

import numpy as np
import pytest

from lessons.common.llm import ScriptedLLM
from lessons.common.seeds import make_rng
from lessons.m13_capstones.c05_secret_word import associations, export
from lessons.m13_capstones.c05_secret_word.agents import (
    LLMPlayer,
    leak,
    parse_reply,
    system_prompt,
)
from lessons.m13_capstones.c05_secret_word.bots import AssociationBot, belief, make_bots
from lessons.m13_capstones.c05_secret_word.first_guess import first_guesses
from lessons.m13_capstones.c05_secret_word.game import (
    PASS,
    PLAYERS,
    Clue,
    Setup,
    check_clue,
    deal,
    is_caught,
    play_match,
    view_for,
)
from lessons.m13_capstones.c05_secret_word.record import to_record
from lessons.m13_capstones.c05_secret_word.words import PACKS, pack_for

KITCHEN = pack_for("In the kitchen")
SETUP = Setup(KITCHEN.topic, KITCHEN.candidates, "kettle", PLAYERS, unlit="Sorrel", first=0)


def scripted_players(replies: dict[str, list[str]]) -> dict[str, LLMPlayer]:
    return {name: LLMPlayer(name, ScriptedLLM(replies[name])) for name in PLAYERS}


def lit(clue1: str, clue2: str, vote: str) -> list[str]:
    return [
        f"NOTE: it is the kettle.\nSUSPECT: nobody\nCLUE: {clue1}",
        f"NOTE: still the kettle.\nSUSPECT: Sorrel\nCLUE: {clue2}",
        f"NOTE: their clues were vague.\nVOTE: {vote}",
    ]


SCRIPT = {
    "Pip": lit("steam", "whistle", "Sorrel"),
    "Bramble": lit("tea", "spout", "Sorrel"),
    "Sorrel": [
        "NOTE: steam and tea, so something hot.\nGUESS: oven\nCLUE: hot",
        "NOTE: whistle and spout: the kettle.\nGUESS: kettle\nCLUE: boil",
        "NOTE: blend in.\nVOTE: Tock",
        "NOTE: whistle gave it away.\nGUESS: kettle",
    ],
    "Tock": lit("morning", "pour", "Sorrel"),
}


# --- what each player is told ------------------------------------------------------


def test_only_the_lit_are_given_the_secret():
    for player in PLAYERS:
        view = view_for(SETUP, player, (), "clue", 1)
        assert view.secret == (None if player == "Sorrel" else "kettle")


def test_the_secret_never_enters_the_unlit_context():
    players = scripted_players(SCRIPT)
    play_match(SETUP, players)
    system = players["Sorrel"].messages[0].content
    assert "UNLIT" in system
    assert '"kettle"' not in system
    # The unlit hears the table words in the rules and the public clues, nothing else.
    heard = [m.content for m in players["Sorrel"].messages if m.role == "user"]
    assert all("secret word is" not in text for text in heard)
    assert '"kettle"' in players["Pip"].messages[0].content


def test_private_notes_stay_in_their_own_context():
    players = scripted_players(SCRIPT)
    play_match(SETUP, players)
    pips_note = "it is the kettle."
    assert any(pips_note in m.content for m in players["Pip"].messages)
    for other in ("Bramble", "Sorrel", "Tock"):
        told = "\n".join(m.content for m in players[other].messages if m.role == "user")
        assert pips_note not in told
        assert "Pip said: steam" in told  # the clue itself is public


def test_first_guesses_start_every_sample_from_a_fresh_context():
    llm = ScriptedLLM(["NOTE: x\nGUESS: Pan\nCLUE: heat", "NOTE: x\nGUESS: pan\nCLUE: metal", "?"])
    assert first_guesses(llm, KITCHEN, 3) == {"pan": 2, "no answer": 1}
    prompts = [[m.content for m in call.messages] for call in llm.calls]
    assert prompts[0] == prompts[1] == prompts[2]


def test_forwarding_whole_replies_leaks_the_secret():
    players = scripted_players(SCRIPT)
    leak(players)
    play_match(SETUP, players)
    told = "\n".join(m.content for m in players["Sorrel"].messages if m.role == "user")
    assert "it is the kettle" in told  # Pip's private note, now in the unlit's context


def test_system_prompts_differ_only_in_the_role_paragraph():
    lit_lines = system_prompt(view_for(SETUP, "Pip", (), "clue", 1)).splitlines()
    unlit_lines = system_prompt(view_for(SETUP, "Sorrel", (), "clue", 1)).splitlines()
    different = [i for i, (a, b) in enumerate(zip(lit_lines, unlit_lines)) if a != b]
    assert different == [0, 8, 9]  # the name, and the two lines of the role paragraph


# --- the referee ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("word", "reason"),
    [
        ("kettle", "too close"),
        ("Kettles", "too close"),
        ("pan", "too close"),
        ("boiling water", "one word"),
        ("steam", "already used"),
        ("", "did not give"),
        (None, "did not give"),
    ],
)
def test_illegal_clues_are_refused(word, reason):
    said = (Clue("Pip", 1, "steam"),)
    assert reason in (check_clue(SETUP, said, word) or "")


def test_a_legal_clue_passes():
    assert check_clue(SETUP, (Clue("Pip", 1, "steam"),), "Whistle!") is None


def test_a_refused_answer_is_asked_again_and_the_table_never_hears_it():
    script = {**SCRIPT, "Pip": ["NOTE: easy.\nSUSPECT: nobody\nCLUE: kettle", *SCRIPT["Pip"]]}
    players = scripted_players(script)
    match = play_match(SETUP, players)
    first = match.turns[0]
    assert first.move.clue == "steam"
    assert [why for _, why in first.rejected] == [
        '"kettle" is too close to "kettle", a word on the table.'
    ]
    assert "The Keeper refuses that answer" in players["Pip"].messages[3].content
    assert all(clue.word != "kettle" for clue in match.clues)


def test_three_bad_answers_forfeit_the_turn():
    script = {**SCRIPT, "Pip": ["CLUE: kettle"] * 3 + SCRIPT["Pip"][1:]}
    match = play_match(SETUP, scripted_players(script))
    assert match.turns[0].forfeited
    assert match.clues[0].word == PASS


def test_a_tie_lets_the_unlit_go():
    assert (
        is_caught(SETUP, {"Pip": "Sorrel", "Bramble": "Sorrel", "Tock": "Pip", "Sorrel": "Pip"})
        is False
    )
    assert is_caught(SETUP, {"Pip": "Sorrel", "Bramble": "Sorrel", "Tock": "Pip", "Sorrel": "Tock"})


def test_scripted_match_plays_to_the_end():
    match = play_match(SETUP, scripted_players(SCRIPT))
    assert [clue.word for clue in match.clues] == [
        "steam", "tea", "hot", "morning", "whistle", "spout", "boil", "pour",
    ]  # fmt: skip
    assert match.tally() == {"Pip": 0, "Bramble": 0, "Sorrel": 3, "Tock": 1}
    assert match.caught
    assert match.final_guess == "kettle"
    assert match.outcome == "unlit_steal"


def test_outcomes():
    wrong = {**SCRIPT, "Sorrel": [*SCRIPT["Sorrel"][:3], "NOTE: a guess.\nGUESS: oven"]}
    assert play_match(SETUP, scripted_players(wrong)).outcome == "lit_win"
    split = {**SCRIPT, "Pip": lit("steam", "whistle", "Tock")}
    assert play_match(SETUP, scripted_players(split)).outcome == "unlit_escape"


def test_deal_is_seeded():
    assert deal(make_rng(3), KITCHEN.topic, KITCHEN.candidates) == deal(
        make_rng(3), KITCHEN.topic, KITCHEN.candidates
    )


# --- parsing ---------------------------------------------------------------------------


def test_parse_reply_separates_private_from_public():
    view = view_for(SETUP, "Pip", (), "clue", 1)
    move = parse_reply('**NOTE:** Tea needs one.\nSuspect: Tock is odd\nCLUE: "Steam".', view)
    assert (move.note, move.suspect, move.clue) == ("Tea needs one.", "Tock", "Steam")
    assert move.vote is None
    assert move.guess is None


def test_parse_reply_reads_a_vote_only_in_the_vote_phase():
    reply = "NOTE: hmm.\nVOTE: Bramble"
    assert parse_reply(reply, view_for(SETUP, "Pip", (), "vote", 2)).vote == "Bramble"
    assert parse_reply(reply, view_for(SETUP, "Pip", (), "clue", 1)).vote is None


# --- the recording ---------------------------------------------------------------------


def test_record_points_each_turn_at_the_context_the_model_read():
    players = scripted_players(SCRIPT)
    record = to_record(play_match(SETUP, players), players)
    json.dumps(record)  # plain JSON
    for turn in record["turns"]:
        context = record["contexts"][turn["player"]]
        assert context[turn["context"] - 1]["role"] == "user"  # the request ended with the ask
        assert context[turn["context"]]["role"] == "assistant"  # and this was the answer
    assert record["turns"][0]["context"] == 2  # system prompt + first ask
    assert record["outcome"] == "unlit_steal"


# --- the association bots --------------------------------------------------------------


def test_belief_is_uniform_without_clues_and_sharpens_with_them():
    strength = np.array([[0.9, 0.1, 0.1], [0.2, 0.2, 0.2]])  # (2 clues, 3 candidates)
    assert np.allclose(belief(strength, []), [1 / 3, 1 / 3, 1 / 3])
    assert np.allclose(belief(strength, [1]), [1 / 3, 1 / 3, 1 / 3])  # a clue that fits all equally
    probs = belief(strength, [0])
    assert probs.argmax() == 0
    assert probs[0] > 0.99
    assert np.isclose(probs.sum(), 1)


def test_committed_associations_match_the_packs():
    strength = associations.load()
    for pack in PACKS:
        assert strength[pack.topic].shape == (len(pack.clues), len(pack.candidates))
        assert strength[pack.topic].min() >= 0
        assert strength[pack.topic].max() <= 1
        assert len(pack.candidates) == 8
        assert len(set(pack.clues)) == len(pack.clues)
    kitchen = strength[KITCHEN.topic]
    boil = KITCHEN.clues.index("boil")
    assert KITCHEN.candidates[int(kitchen[boil].argmax())] == "kettle"


def test_strengths_are_cosine_similarities():
    def embed(words):  # a made-up two-dimensional embedding
        table = {"kettle": [1, 0], "toaster": [0, 1], "steam": [0.6, 0.8]}
        return np.array([table.get(w, [1, 0]) for w in words], dtype=float)

    pack = type(KITCHEN)("t", ("kettle", "toaster"), ("steam",))
    assert np.allclose(associations.strengths(pack, embed), [[0.6, 0.8]])


def test_bots_play_legal_matches_and_the_unlit_bot_has_no_secret():
    strength = associations.load()
    outcomes = set()
    for seed in range(40):
        pack = PACKS[seed % len(PACKS)]
        setup = deal(make_rng(seed), pack.topic, pack.candidates)
        match = play_match(setup, make_bots(setup, pack, strength[pack.topic]))
        assert not any(turn.forfeited or turn.rejected for turn in match.turns)
        assert len(match.clues) == 8
        assert len(match.votes) == 4
        outcomes.add(match.outcome)
    assert outcomes == {"lit_win", "unlit_steal", "unlit_escape"}


def test_a_cautious_bot_gives_away_less():
    strength = associations.load()[KITCHEN.topic]
    view = view_for(SETUP, "Pip", (), "clue", 1)
    kettle = KITCHEN.candidates.index("kettle")

    def leak(caution: float) -> float:
        word = AssociationBot("Pip", KITCHEN, strength, caution).give_clue(view).clue
        return belief(strength, [KITCHEN.clues.index(word)])[kettle]

    assert leak(1.0) < leak(0.0)


# --- the export ------------------------------------------------------------------------


@pytest.fixture
def few_deals(monkeypatch):
    """The real export simulates 800 bot deals per setting; the tests need a handful."""
    monkeypatch.setattr(export, "BOT_DEALS", 16)


def test_export_is_deterministic(tmp_data_dir, few_deals):
    export.main()
    first = {p.name: p.read_bytes() for p in (tmp_data_dir / export.LESSON).iterdir()}
    export.main()
    second = {p.name: p.read_bytes() for p in (tmp_data_dir / export.LESSON).iterdir()}
    assert first == second
    assert set(first) == {"matches.json", "stats.json", "live.json"}


def test_exported_matches_keep_the_unlit_in_the_dark(tmp_data_dir, few_deals):
    export.main()
    data = json.loads((tmp_data_dir / export.LESSON / "matches.json").read_text())["data"]
    assert data["matches"], "no recordings were exported"
    for match in data["matches"]:
        setup = match["setup"]
        system = match["contexts"][setup["unlit"]][0]["content"]
        assert "UNLIT" in system
        assert f'secret word is "{setup["secret"]}"' not in system
        for name in setup["players"]:
            if name != setup["unlit"]:
                assert (
                    f'secret word is "{setup["secret"]}"' in match["contexts"][name][0]["content"]
                )
