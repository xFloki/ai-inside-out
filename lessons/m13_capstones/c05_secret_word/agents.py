"""A language model as a player: one private context per agent.

Each :class:`LLMPlayer` keeps its own list of messages. The system prompt is written
from the player's :class:`~lessons.m13_capstones.c05_secret_word.game.View`, so the
secret word is in a lit player's context and absent from the unlit's. After that the
player hears only what was said out loud, plus its own earlier answers, including the
private notes it wrote to itself.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from lessons.common.llm import LLM, Completion, Message
from lessons.m13_capstones.c05_secret_word.game import Clue, Move, View

RULES = """\
You are {me}, one of four lantern keepers playing a word game around a fire. The players, in seat order: {players}.

Rules
- The topic is "{topic}". Eight words lie on the table: {candidates}.
- The Keeper secretly picked one of them. Three players, the lit, were told the secret word. One player, the unlit, was not. Nobody knows who the unlit is.
- There are two rounds. On your turn you say one clue: a single word that is not on the table and was not said before.
- Then everyone votes for who they think is the unlit. If the unlit gets the most votes they are caught, but they may then guess the secret word, and a right guess wins them the game anyway."""

# region: role_prompts
LIT = """\
Your lantern is LIT. The secret word is "{secret}".
Your clues must show the other lit players that you know the \
word. Do not make them so obvious that the unlit can work the \
word out. Watch for a player whose clues fit the word badly."""

UNLIT = """\
Your lantern is UNLIT. You were not told the secret word.
Hide it. Use the other players' clues to work out which word on \
the table is the secret, and give clues that fit it so nobody \
suspects you."""
# endregion

CLUE_FORMAT = {
    "lit": 'NOTE: one short private sentence about your reasoning\nSUSPECT: the player you suspect most right now, or "nobody"\nCLUE: one word',
    "unlit": "NOTE: one short private sentence about your reasoning\nGUESS: the word on the table you now think is the secret\nCLUE: one word",
}
VOTE_FORMAT = (
    "NOTE: one short private sentence about your reasoning\nVOTE: one player's name, not your own"
)
GUESS_FORMAT = (
    "NOTE: one short private sentence about your reasoning\nGUESS: one word from the table"
)


def system_prompt(view: View) -> str:
    """Rules everyone gets, then the one paragraph that differs between lit and unlit."""
    rules = RULES.format(
        me=view.me,
        players=", ".join(view.players),
        topic=view.topic,
        candidates=", ".join(view.candidates),
    )
    role = LIT.format(secret=view.secret) if view.role == "lit" else UNLIT
    return f"{rules}\n\n{role}\n\nOnly your CLUE and your VOTE are heard by the others. Everything else you write stays private."


def _field(text: str, name: str) -> str | None:
    """The value after ``NAME:`` on its own line, without quotes or markdown."""
    match = re.search(rf"^\W*{name}\W*:\s*(.+)$", text, re.IGNORECASE | re.MULTILINE)
    if not match:
        return None
    value = match.group(1).strip().strip("*` ")
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value.strip()


def _name_in(value: str | None, players: tuple[str, ...]) -> str | None:
    if value:
        for player in players:
            if re.search(rf"\b{player}\b", value, re.IGNORECASE):
                return player
    return None


def _word(value: str | None) -> str | None:
    """A clue or guess without the quotes and full stop a model tends to add."""
    return value.strip("\"'.,!*` ") if value else None


# region: parse_reply
def parse_reply(text: str, view: View) -> Move:
    """Split a reply into what is private (note, suspect, belief) and what is said out loud."""
    clue = _word(_field(text, "CLUE"))
    guess = _word(_field(text, "GUESS"))
    return Move(
        clue=clue if view.phase == "clue" else None,
        vote=_name_in(_field(text, "VOTE"), view.players) if view.phase == "vote" else None,
        guess=guess if view.phase == "guess" else None,
        note=_field(text, "NOTE") or "",
        suspect=_name_in(_field(text, "SUSPECT"), view.players),
        belief=guess.lower() if guess and view.phase == "clue" else None,
        raw=text,
    )


# endregion


@dataclass
class Call:
    """One request to the model: how much context went in, what came out, how long it took."""

    n_messages: int  # the request was messages[:n_messages]
    input_tokens: int
    output_tokens: int
    seconds: float


@dataclass
class LLMPlayer:
    """A player whose every move is one chat completion over its own private context."""

    name: str
    llm: LLM
    temperature: float = 0.7
    seed: int | None = None
    max_tokens: int = 90
    messages: list[Message] = field(default_factory=list)
    calls: list[Call] = field(default_factory=list)
    overhears: dict[str, LLMPlayer] | None = None  # the leak experiment, see `leak`
    clue_replies: dict[int, str] = field(default_factory=dict)  # round -> full reply
    _heard: int = 0  # how many public clues are already in this player's context

    # region: tell
    def _news(self, view: View) -> str:
        """Public clues this player has not been told yet, as one sentence each."""
        new, self._heard = view.clues[self._heard :], len(view.clues)
        return "\n".join(self._heard_as(clue) for clue in new)

    def _heard_as(self, clue: Clue) -> str:
        if clue.player == self.name:
            return f"You said: {clue.word}"
        if self.overhears:  # the bug: pass on the whole reply instead of the public clue
            return f"{clue.player} said: {self.overhears[clue.player].clue_replies[clue.round]}"
        return f"{clue.player} said: {clue.word}"

    def _user_turn(self, view: View, error: str | None) -> str:
        if error:
            return f"The Keeper refuses that answer: {error} Answer again in the same format."
        news = self._news(view)
        if view.phase == "clue":
            used = ", ".join(clue.word for clue in view.clues) or "none yet"
            ask = f"Round {view.round} of 2. It is your turn, {self.name}. Clues already used: {used}. Answer in exactly this format:\n{CLUE_FORMAT[view.role]}"
        elif view.phase == "vote":
            board = "\n".join(f"{p}: {', '.join(view.clues_of(p))}" for p in view.players)
            ask = f"Both rounds are over. All clues:\n{board}\n\nVote for the unlit. Answer in exactly this format:\n{VOTE_FORMAT}"
        else:
            ask = f"You were caught with {view.votes_against_me} votes. You get one guess at the secret word. Answer in exactly this format:\n{GUESS_FORMAT}"
        return f"{news}\n\n{ask}" if news else ask

    # endregion

    # region: act
    def _act(self, view: View, error: str | None) -> Move:
        if not self.messages:
            self.messages.append(Message.system(system_prompt(view)))
        self.messages.append(Message.user(self._user_turn(view, error)))

        reply = self._complete()

        # The whole reply, private note included, goes back
        # into this player's own context and into no other.
        self.messages.append(Message.assistant(reply.text))
        if view.phase == "clue":
            self.clue_replies[view.round] = reply.text
        return parse_reply(reply.text, view)

    # endregion

    def _complete(self) -> Completion:
        """One request with everything this player knows, timed and counted."""
        started = time.perf_counter()
        seed = None if self.seed is None else self.seed + len(self.calls)
        reply = self.llm.chat(
            self.messages, max_tokens=self.max_tokens, temperature=self.temperature, seed=seed
        )
        self.calls.append(
            Call(
                len(self.messages),
                reply.usage.input_tokens,
                reply.usage.output_tokens,
                time.perf_counter() - started,
            )
        )
        return reply

    def give_clue(self, view: View, error: str | None = None) -> Move:
        return self._act(view, error)

    def cast_vote(self, view: View, error: str | None = None) -> Move:
        return self._act(view, error)

    def guess_secret(self, view: View, error: str | None = None) -> Move:
        return self._act(view, error)


def leak(players: dict[str, LLMPlayer]) -> None:
    """Break the isolation on purpose: everyone now hears each other's full replies.

    This is the bug of an orchestrator that forwards whole messages between agents instead
    of the one field that was meant to be public.
    """
    for player in players.values():
        player.overhears = players
