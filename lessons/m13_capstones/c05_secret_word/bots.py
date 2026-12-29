"""Players without a language model: they reason with word-association numbers.

An :class:`AssociationBot` plays Unlit with one table of numbers: how strongly each
clue in a hand-written vocabulary is tied to each word on the table (cosine similarity
of sentence embeddings, see ``associations.py``). Everything it does is a few lines of
arithmetic on that table, which makes it a baseline you can read in full, and the
opponent the page uses when you take a seat yourself, because it runs instantly in a
browser.

Like every player it receives a :class:`View`, so it is under the same information
limits as the language models: the unlit bot has no secret word to look up.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from lessons.m13_capstones.c05_secret_word.game import Clue, Move, Setup, View, check_clue
from lessons.m13_capstones.c05_secret_word.words import Pack

BELIEF_TEMPERATURE = 0.12  # lower = one fitting clue moves the belief further
#: How much each character holds back when it knows the word. 0 = say the best clue.
CAUTION = {"Pip": 0.05, "Bramble": 0.4, "Sorrel": 0.2, "Tock": 0.1}


# region: belief
def belief(strength: np.ndarray, clue_rows: list[int]) -> np.ndarray:
    """Probability of each candidate being the secret, given the clues heard so far.

    Each clue adds its strength to every candidate's score, and a softmax turns the
    scores into probabilities. With no clues, every candidate is equally likely.
    """
    scores = strength[clue_rows].sum(axis=0)  # (n_candidates,)
    logits = scores / BELIEF_TEMPERATURE
    probs = np.exp(logits - logits.max())
    return probs / probs.sum()


# endregion


@dataclass
class AssociationBot:
    name: str
    pack: Pack
    strength: np.ndarray  # (n_clues, n_candidates), values in [0, 1]
    caution: float = 0.5

    def _rows(self, words: tuple[str, ...]) -> list[int]:
        """Vocabulary rows of the given clue words. Words the bot has no numbers for are skipped."""
        return [self.pack.clues.index(word) for word in words if word in self.pack.clues]

    def _legal_rows(self, view: View) -> list[int]:
        setup = Setup(view.topic, view.candidates, "", view.players, "")
        return [
            row
            for row, word in enumerate(self.pack.clues)
            if check_clue(setup, view.clues, word) is None
        ]

    def _others(self, view: View) -> tuple[Clue, ...]:
        return tuple(clue for clue in view.clues if clue.player != self.name)

    def _fit(self, view: View, player: str, weights: np.ndarray) -> float:
        """How well a player's clues fit the word, averaged over ``weights`` on the candidates."""
        rows = self._rows(view.clues_of(player))
        if not rows:
            return 0.0
        return float((self.strength[rows] @ weights).mean())

    def _weights(self, view: View) -> np.ndarray:
        """What this bot thinks the secret is: certain when lit, a belief when unlit."""
        if view.secret is not None:
            return np.eye(len(view.candidates))[view.candidates.index(view.secret)]
        return belief(self.strength, self._rows(tuple(c.word for c in self._others(view))))

    def _most_suspicious(self, view: View) -> str | None:
        weights = self._weights(view)
        spoken = [p for p in view.players if p != self.name and view.clues_of(p)]
        if not spoken:
            return None
        return min(spoken, key=lambda player: self._fit(view, player, weights))

    # region: lit_clue
    def _lit_clue(self, view: View) -> Move:
        """Say a word that fits the secret, minus a penalty for how much it gives away."""
        secret = view.candidates.index(view.secret or "")
        legal = self._legal_rows(view)
        heard = self.strength[self._rows(tuple(c.word for c in view.clues))].sum(axis=0)
        fit = self.strength[legal, secret]  # (n_legal,)
        # What would someone who only hears the clues believe after each possible clue?
        logits = (heard + self.strength[legal]) / BELIEF_TEMPERATURE  # (n_legal, n_candidates)
        probs = np.exp(logits - logits.max(axis=1, keepdims=True))
        leak = (probs / probs.sum(axis=1, keepdims=True))[:, secret]  # (n_legal,)
        best = int(np.argmax(fit - self.caution * leak))
        best_row, best_leak = legal[best], float(leak[best])
        word = self.pack.clues[best_row]
        note = (
            f'"{word}" fits {view.secret} at {self.strength[best_row, secret]:.2f}; after it '
            f"a listener would put {best_leak:.0%} on {view.secret}."
        )
        return Move(clue=word, note=note, suspect=self._most_suspicious(view))

    # endregion

    # region: unlit_clue
    def _unlit_clue(self, view: View) -> Move:
        """Guess the word from the others' clues, then say what fits the likely words best."""
        probs = self._weights(view)  # (n_candidates,)
        legal = self._legal_rows(view)
        expected_fit = self.strength[legal] @ probs  # (n_legal,)
        word = self.pack.clues[legal[int(np.argmax(expected_fit))]]
        guess = view.candidates[int(np.argmax(probs))]
        note = (
            f"No clues to go on, so a word that fits the whole topic: {word}."
            if not self._others(view)
            else f'The clues point to {guess} ({probs.max():.0%}). "{word}" fits what is likely.'
        )
        return Move(clue=word, note=note, belief=guess)

    # endregion

    def give_clue(self, view: View, error: str | None = None) -> Move:
        return self._lit_clue(view) if view.role == "lit" else self._unlit_clue(view)

    def cast_vote(self, view: View, error: str | None = None) -> Move:
        target = self._most_suspicious(view) or next(p for p in view.players if p != self.name)
        fit = self._fit(view, target, self._weights(view))
        about = view.secret or "the word I believe in"
        note = f"{target}'s clues fit {about} worst (average {fit:.2f})."
        return Move(vote=target, note=note)

    def guess_secret(self, view: View, error: str | None = None) -> Move:
        probs = self._weights(view)
        guess = view.candidates[int(np.argmax(probs))]
        return Move(guess=guess, note=f"Most likely from the others' clues: {probs.max():.0%}.")


def make_bots(setup: Setup, pack: Pack, strength: np.ndarray) -> dict[str, AssociationBot]:
    return {
        name: AssociationBot(name, pack, strength, CAUTION.get(name, 0.5)) for name in setup.players
    }
