"""Constrained decoding: the grammar removes tokens before the model picks one.

A language model writes one token at a time by scoring every token of its
vocabulary (the logits) and picking from the scores. Constrained decoding adds one
step in between: every token that would break the grammar gets a score of minus
infinity, so it can never be picked. What is left is renormalized by the softmax.

The grammar lives in ``grammar.py`` and works on characters; a model works on
tokens, which are one or several characters. ``allowed_tokens`` bridges the two by
walking each token's characters through the state machine.

Run the demo from the repository root (a toy model with a 12-token vocabulary):

    uv run python -m lessons.m06_working_with_llms.l02_structured_output.constrain
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import ClassVar, Protocol

import numpy as np

from lessons.m06_working_with_llms.l02_structured_output.grammar import Machine, compile_schema


class TokenModel(Protocol):
    """All that decoding needs from a model: its vocabulary and next-token logits."""

    vocab: Sequence[str]  # vocab[i] is the text of token i ("" for tokens that are not text)

    def logits(self, token_ids: Sequence[int]) -> np.ndarray:  # (vocab,)
        """Scores for the token that follows ``token_ids``."""
        ...


def softmax(logits: np.ndarray) -> np.ndarray:
    """Logits to probabilities. A logit of minus infinity becomes probability 0."""
    shifted = logits - np.max(logits)
    exp = np.exp(shifted)
    return exp / exp.sum()


# region: mask
def allowed_tokens(machine: Machine, state: int, vocab: Sequence[str]) -> np.ndarray:
    """Which tokens keep the output valid from ``state``. Shape ``(vocab,)``, boolean.

    A token is allowed when every one of its characters has an edge to follow.
    """
    mask = np.zeros(len(vocab), dtype=bool)
    for token_id, text in enumerate(vocab):
        mask[token_id] = text != "" and machine.walk(state, text) is not None
    return mask


# endregion


@dataclass(frozen=True)
class Step:
    """What happened at one position of the output, kept for the page and the tests."""

    state: int  # grammar state before the token
    probs: np.ndarray  # (vocab,) what the model wanted
    mask: np.ndarray  # (vocab,) what the grammar allows
    constrained_probs: np.ndarray  # (vocab,) what is left, renormalized
    token_id: int  # the token that was picked

    @property
    def kept_mass(self) -> float:
        """How much of the model's probability the grammar kept. Low means it was forced."""
        return float(self.probs[self.mask].sum())


# region: decode
def constrained_decode(
    model: TokenModel,
    machine: Machine,
    prompt_ids: Sequence[int],
    *,
    max_tokens: int = 64,
    temperature: float = 0.0,
    rng: np.random.Generator | None = None,
) -> list[Step]:
    """Generate tokens until the grammar is complete. Returns one ``Step`` per token."""
    token_ids = list(prompt_ids)
    state = machine.start
    steps: list[Step] = []
    while state != machine.accept and len(steps) < max_tokens:
        logits = model.logits(token_ids)  # (vocab,)
        mask = allowed_tokens(machine, state, model.vocab)  # (vocab,)
        if not mask.any():
            raise RuntimeError(f"No token in the vocabulary fits the grammar in state {state}.")

        masked_logits = np.where(mask, logits, -np.inf)  # forbidden tokens can never win
        if temperature == 0.0:
            constrained_probs = softmax(masked_logits)
            token_id = int(np.argmax(masked_logits))
        else:
            assert rng is not None, "sampling needs a random generator"
            constrained_probs = softmax(masked_logits / temperature)
            token_id = int(rng.choice(len(constrained_probs), p=constrained_probs))

        steps.append(Step(state, softmax(logits), mask, constrained_probs, token_id))
        token_ids.append(token_id)
        state = machine.walk(state, model.vocab[token_id])  # the grammar reads the new token
    return steps


# endregion


def text_of(steps: Sequence[Step], vocab: Sequence[str]) -> str:
    return "".join(vocab[step.token_id] for step in steps)


def free_decode(
    model: TokenModel, prompt_ids: Sequence[int], *, stop_id: int, max_tokens: int = 64
) -> list[int]:
    """Greedy decoding with no grammar, for comparison: the most likely token every time."""
    token_ids = list(prompt_ids)
    while len(token_ids) - len(prompt_ids) < max_tokens:
        token_id = int(np.argmax(model.logits(token_ids)))
        if token_id == stop_id:
            break
        token_ids.append(token_id)
    return token_ids[len(prompt_ids) :]


# region: toy
TOY_VOCAB = ("Sure", "!", " yes", "{", '"', "urgent", '":', ":", " ", "true", "false", "}")
TOY_SCHEMA = {"type": "object", "properties": {"urgent": {"type": "boolean"}}}


class ToyModel:
    """A stand-in for a language model: 12 tokens and logits you can read.

    It behaves like a chatty model asked "Is this urgent? Answer in JSON": most of
    its probability is on starting with "Sure", and once it does write the JSON it
    leans towards ``true``. The scores depend only on the previous token.
    """

    vocab = TOY_VOCAB

    #: previous token -> logits of the tokens it likes next (every other token gets -4)
    NEXT: ClassVar[dict[str | None, dict[str, float]]] = {
        None: {"Sure": 2.0, "{": 1.0, " yes": 0.5},
        "Sure": {"!": 2.0, "{": 0.0},
        "!": {"{": 1.5, " yes": 1.0},
        "{": {'"': 3.0},
        '"': {"urgent": 3.0},
        "urgent": {'":': 3.0, '"': 1.0},
        ":": {" ": 2.0, "true": 1.0, "false": 0.0},
        '":': {" ": 2.0, "true": 1.0, "false": 0.0},
        " ": {"true": 1.5, "false": 1.0, " yes": 0.5},
        "true": {"}": 3.0},
        "false": {"}": 3.0},
        "}": {"!": 0.0},
    }

    def logits(self, token_ids: Sequence[int]) -> np.ndarray:
        previous = self.vocab[token_ids[-1]] if token_ids else None
        likes = self.NEXT[previous]
        return np.array([likes.get(token, -4.0) for token in self.vocab])


# endregion


def main() -> None:
    model, machine = ToyModel(), compile_schema(TOY_SCHEMA)
    free = free_decode(model, [], stop_id=TOY_VOCAB.index("!"), max_tokens=3)
    print("Without a grammar the toy model starts with:", repr("".join(TOY_VOCAB[i] for i in free)))
    print("\nWith the grammar, token by token:")
    steps = constrained_decode(model, machine, [])
    for step in steps:
        allowed = [TOY_VOCAB[i] for i in np.flatnonzero(step.mask)]
        wanted = TOY_VOCAB[int(np.argmax(step.probs))]
        print(
            f"  allowed {allowed!s:28} model wanted {wanted!r:9} "
            f"kept {step.kept_mass:6.1%}  picked {TOY_VOCAB[step.token_id]!r}"
        )
    print("\nOutput:", text_of(steps, TOY_VOCAB))


if __name__ == "__main__":
    main()
