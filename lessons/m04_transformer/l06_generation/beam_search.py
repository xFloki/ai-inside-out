"""Beam search: instead of committing to one token at a time, keep the best few sequences.

Sampling asks "what is a plausible next token?". Beam search asks a different
question: "which whole continuation has the highest probability?". It cannot check
them all (65 characters, 20 steps: 65**20 sequences), so it keeps only the
``beam_width`` best prefixes at every step.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from lessons.m04_transformer.l06_generation.sampling import LogitsFn


def log_softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits.astype(np.float64) - logits.max()
    return shifted - np.log(np.exp(shifted).sum())


# region: beam_search
def beam_search(
    logits_fn: LogitsFn, start_ids: Sequence[int], beam_width: int, max_new_tokens: int
) -> tuple[list[tuple[list[int], float]], list[dict]]:
    """Returns the final beams as (new token ids, total log-probability), best first.

    The second value records every step for the lesson page: the candidates that were
    scored and which of them survived.
    """
    beams: list[tuple[list[int], float]] = [([], 0.0)]  # (tokens added so far, log-probability)
    history = []
    for _ in range(max_new_tokens):
        candidates = []
        for parent, (tokens, score) in enumerate(beams):
            log_probs = log_softmax(logits_fn([*start_ids, *tokens]))
            # A beam can only contribute beam_width survivors, so score only its best few tokens.
            for token in np.argsort(-log_probs, kind="stable")[:beam_width]:
                candidates.append((score + float(log_probs[token]), parent, int(token)))
        candidates.sort(key=lambda c: -c[0])
        survivors = candidates[:beam_width]
        history.append(
            [
                {"parent": parent, "token": token, "score": score, "kept": i < beam_width}
                for i, (score, parent, token) in enumerate(candidates)
            ]
        )
        beams = [([*beams[parent][0], token], score) for score, parent, token in survivors]
    return beams, history


# endregion


def sequence_log_prob(
    logits_fn: LogitsFn, start_ids: Sequence[int], tokens: Sequence[int]
) -> float:
    """Log-probability the model gives to ``tokens`` as a continuation of ``start_ids``."""
    ids = list(start_ids)
    total = 0.0
    for token in tokens:
        total += float(log_softmax(logits_fn(ids))[token])
        ids.append(token)
    return total
