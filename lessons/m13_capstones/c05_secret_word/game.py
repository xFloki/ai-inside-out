"""Unlit: the rules, and the referee that decides what each player is told.

Four lantern keepers sit around a fire. A topic and eight words lie on the table. The
referee (the Keeper) picks one of the eight as the secret word and tells it to three of
the players, the lit. The fourth, the unlit, is told nothing, and nobody knows who that is.

    1. Two rounds of clues: on your turn you say one word.
    2. Everyone votes for who they think is the unlit.
    3. If the unlit has the most votes they are caught, and get one guess at the
       secret word. A right guess steals the win.

Nothing in this file knows what a language model is. A player is anything with three
methods (see :class:`Player`); the referee hands it a :class:`View`, which holds only
what that player is allowed to know, and checks what comes back.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

import numpy as np

Role = Literal["lit", "unlit"]
Phase = Literal["clue", "vote", "guess"]
Outcome = Literal["lit_win", "unlit_steal", "unlit_escape"]

PLAYERS = ("Pip", "Bramble", "Sorrel", "Tock")
ROUNDS = 2
MAX_ATTEMPTS = 3  # tries a player gets to produce a legal move before the turn is forfeited
PASS = "-"  # what the table hears when a turn is forfeited


# region: setup
@dataclass(frozen=True)
class Setup:
    """Everything the referee knows before the first clue. Players never see this object."""

    topic: str
    candidates: tuple[str, ...]  # the eight words on the table, public
    secret: str  # one of the candidates, private to the lit
    players: tuple[str, ...]  # in seat order
    unlit: str  # one of the players, private to that player
    first: int = 0  # seat that opens each round

    @property
    def order(self) -> tuple[str, ...]:
        """Speaking order: seat order, starting from ``first``."""
        n = len(self.players)
        return tuple(self.players[(self.first + i) % n] for i in range(n))

    def role_of(self, player: str) -> Role:
        return "unlit" if player == self.unlit else "lit"


def deal(
    rng: np.random.Generator,
    topic: str,
    candidates: tuple[str, ...],
    players: tuple[str, ...] = PLAYERS,
) -> Setup:
    """Pick the secret word, the unlit player and who speaks first, all at random."""
    secret = candidates[int(rng.integers(len(candidates)))]
    unlit = players[int(rng.integers(len(players)))]
    first = int(rng.integers(len(players)))
    return Setup(topic, tuple(candidates), secret, tuple(players), unlit, first)


# endregion


@dataclass(frozen=True)
class Clue:
    """One public clue. ``word`` is ``PASS`` when the player forfeited the turn."""

    player: str
    round: int
    word: str


# region: view
@dataclass(frozen=True)
class View:
    """What one player is allowed to know at one moment. The only thing a player ever gets."""

    me: str
    role: Role
    secret: str | None  # None for the unlit: the word is simply not there
    topic: str
    candidates: tuple[str, ...]
    players: tuple[str, ...]
    clues: tuple[Clue, ...]  # every clue said so far, in order: public
    phase: Phase
    round: int
    votes_against_me: int | None = None  # only set when the caught unlit makes the last guess

    def clues_of(self, player: str) -> tuple[str, ...]:
        return tuple(clue.word for clue in self.clues if clue.player == player)


def view_for(
    setup: Setup,
    player: str,
    clues: tuple[Clue, ...],
    phase: Phase,
    round: int,
    votes_against_me: int | None = None,
) -> View:
    """Build one player's view. This is the only place the secret word can leave the referee."""
    role = setup.role_of(player)
    return View(
        me=player,
        role=role,
        secret=setup.secret if role == "lit" else None,
        topic=setup.topic,
        candidates=setup.candidates,
        players=setup.players,
        clues=clues,
        phase=phase,
        round=round,
        votes_against_me=votes_against_me,
    )


# endregion


@dataclass(frozen=True)
class Move:
    """What a player answers. Only one of ``clue``, ``vote`` and ``guess`` is public.

    ``note`` is the player's private reasoning. ``suspect`` (a lit player's current
    suspicion) and ``belief`` (the unlit's current guess at the word) are private too:
    the referee records them for the replay and tells nobody.
    """

    clue: str | None = None
    vote: str | None = None
    guess: str | None = None
    note: str = ""
    suspect: str | None = None
    belief: str | None = None
    raw: str = ""  # the unparsed reply, when the player is a language model


class Player(Protocol):
    """Anything that can play. ``error`` is set when the previous answer was rejected."""

    name: str

    def give_clue(self, view: View, error: str | None = None) -> Move: ...

    def cast_vote(self, view: View, error: str | None = None) -> Move: ...

    def guess_secret(self, view: View, error: str | None = None) -> Move: ...


def normalize(word: str) -> str:
    """Lowercase and strip everything that is not a letter, so "Steam!" equals "steam"."""
    return re.sub(r"[^a-z]", "", word.lower())


# region: check_clue
def check_clue(setup: Setup, clues: tuple[Clue, ...], word: str | None) -> str | None:
    """Return why a clue is illegal, or None when it may be said out loud.

    The referee runs this on every clue before anyone hears it. It is what stops a
    lit player from saying the secret word by accident, whatever the model wrote.
    """
    if not word or not normalize(word):
        return "You did not give a clue."
    if len(word.split()) > 1:
        return "A clue is one word."
    said = normalize(word)
    for candidate in setup.candidates:
        on_table = normalize(candidate)
        if said == on_table or said.startswith(on_table) or on_table.startswith(said):
            return f'"{word}" is too close to "{candidate}", a word on the table.'
    if said in {normalize(clue.word) for clue in clues}:
        return f'"{word}" was already used as a clue.'
    return None


# endregion


def check_vote(setup: Setup, voter: str, target: str | None) -> str | None:
    if target is None or target not in setup.players:
        return f"Vote for one of: {', '.join(p for p in setup.players if p != voter)}."
    if target == voter:
        return "You cannot vote for yourself."
    return None


def check_guess(setup: Setup, word: str | None) -> str | None:
    if word is None or normalize(word) not in {normalize(c) for c in setup.candidates}:
        return f"Guess one of the words on the table: {', '.join(setup.candidates)}."
    return None


@dataclass
class Turn:
    """One accepted move, with everything the replay needs to show around it."""

    index: int
    player: str
    phase: Phase
    round: int
    move: Move
    rejected: list[tuple[Move, str]] = field(default_factory=list)  # (answer, why it was refused)
    forfeited: bool = False


@dataclass
class Match:
    setup: Setup
    turns: list[Turn]
    votes: dict[str, str]
    caught: bool
    final_guess: str | None
    outcome: Outcome

    @property
    def clues(self) -> tuple[Clue, ...]:
        return tuple(
            Clue(turn.player, turn.round, turn.move.clue or PASS)
            for turn in self.turns
            if turn.phase == "clue"
        )

    def tally(self) -> dict[str, int]:
        counts = Counter(self.votes.values())
        return {player: counts.get(player, 0) for player in self.setup.players}


def is_caught(setup: Setup, votes: dict[str, str]) -> bool:
    """The unlit is caught only with strictly more votes than anyone else. A tie lets them go."""
    counts = Counter(votes.values())
    against_unlit = counts.get(setup.unlit, 0)
    others = [n for player, n in counts.items() if player != setup.unlit]
    return against_unlit > max(others, default=0)


def _ask(method: Any, view: View, check: Any) -> tuple[Move, list[tuple[Move, str]], bool]:
    """Ask a player for a move until it is legal, at most ``MAX_ATTEMPTS`` times."""
    rejected: list[tuple[Move, str]] = []
    error: str | None = None
    for _ in range(MAX_ATTEMPTS):
        move = method(view, error)
        error = check(move)
        if error is None:
            return move, rejected, False
        rejected.append((move, error))
    return Move(note="(no legal answer)"), rejected, True


# region: play_match
def play_match(setup: Setup, players: dict[str, Player]) -> Match:
    """Run one match. The referee owns the state; players only ever receive views."""
    turns: list[Turn] = []
    clues: tuple[Clue, ...] = ()

    for round in range(1, ROUNDS + 1):
        for name in setup.order:
            view = view_for(setup, name, clues, "clue", round)
            move, rejected, forfeited = _ask(
                players[name].give_clue,
                view,
                lambda m, clues=clues: check_clue(setup, clues, m.clue),
            )
            word = PASS if forfeited else normalize(move.clue or "")
            clues += (Clue(name, round, word),)  # from here on, everyone can see it
            move = Move(**{**move.__dict__, "clue": word})
            turns.append(Turn(len(turns), name, "clue", round, move, rejected, forfeited))

    # Votes are secret ballots: every player votes on the same view of the clues.
    votes: dict[str, str] = {}
    for name in setup.order:
        view = view_for(setup, name, clues, "vote", ROUNDS)
        move, rejected, forfeited = _ask(
            players[name].cast_vote, view, lambda m, name=name: check_vote(setup, name, m.vote)
        )
        if not forfeited:
            votes[name] = move.vote or ""
        turns.append(Turn(len(turns), name, "vote", ROUNDS, move, rejected, forfeited))

    caught = is_caught(setup, votes)
    final_guess: str | None = None
    if caught:
        against = Counter(votes.values())[setup.unlit]
        view = view_for(setup, setup.unlit, clues, "guess", ROUNDS, votes_against_me=against)
        move, rejected, forfeited = _ask(
            players[setup.unlit].guess_secret, view, lambda m: check_guess(setup, m.guess)
        )
        final_guess = None if forfeited else normalize(move.guess or "")
        turns.append(Turn(len(turns), setup.unlit, "guess", ROUNDS, move, rejected, forfeited))

    outcome: Outcome
    if not caught:
        outcome = "unlit_escape"
    elif final_guess == normalize(setup.secret):
        outcome = "unlit_steal"
    else:
        outcome = "lit_win"
    return Match(setup, turns, votes, caught, final_guess, outcome)


# endregion
