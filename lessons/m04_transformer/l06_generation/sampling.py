"""Samplers from scratch: every way this lesson turns logits into the next token.

A language model ends in a vector of logits, one score per vocabulary entry. It does
not say which token comes next. That is decided here, by a few lines of code that
reshape the scores and then roll a die. Each function takes logits of shape ``(V,)``
and returns logits of the same shape, so they chain in any order.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

LogitsFn = Callable[[Sequence[int]], np.ndarray]  # token ids so far -> logits for the next token


def softmax(logits: np.ndarray) -> np.ndarray:
    """Turn scores into probabilities. A score of -inf becomes probability 0."""
    e = np.exp(logits - logits.max())
    return e / e.sum()


# region: temperature
def apply_temperature(logits: np.ndarray, temperature: float) -> np.ndarray:
    """Divide the logits by T. Below 1 the favorite wins more often; above 1 the tail does."""
    return logits / temperature


# endregion


# region: top_k
def top_k_filter(logits: np.ndarray, k: int) -> np.ndarray:
    """Keep the k highest logits and rule the rest out."""
    if k <= 0 or k >= len(logits):
        return logits
    kth_largest = np.sort(logits)[-k]
    return np.where(logits < kth_largest, -np.inf, logits)


# endregion


# region: top_p
def top_p_filter(logits: np.ndarray, p: float) -> np.ndarray:
    """Nucleus sampling: keep the smallest set of top tokens whose probability adds up to p."""
    if p >= 1.0:
        return logits
    order = np.argsort(-logits, kind="stable")  # most likely first
    probs = softmax(logits)[order]
    mass_before = np.cumsum(probs) - probs  # probability of everything ranked above a token
    keep = order[mass_before < p]  # the first token always stays
    filtered = np.full_like(logits, -np.inf)
    filtered[keep] = logits[keep]
    return filtered


# endregion


# region: repetition_penalty
def apply_repetition_penalty(
    logits: np.ndarray, previous_ids: Sequence[int], penalty: float
) -> np.ndarray:
    """Make every token that already appeared less likely (the idea is from the CTRL paper)."""
    if penalty == 1.0 or len(previous_ids) == 0:
        return logits
    seen = np.unique(np.asarray(previous_ids))
    out = logits.copy()
    # Dividing a positive logit or multiplying a negative one both push it down.
    out[seen] = np.where(out[seen] > 0, out[seen] / penalty, out[seen] * penalty)
    return out


# endregion


# region: pipeline
@dataclass(frozen=True)
class SamplingConfig:
    temperature: float = 1.0  # 0 means greedy: always the top token
    top_k: int = 0  # 0 means off
    top_p: float = 1.0  # 1 means off
    repetition_penalty: float = 1.0  # 1 means off
    penalty_window: int = 64  # how far back the repetition penalty looks


def next_token_probs(
    logits: np.ndarray, previous_ids: Sequence[int], config: SamplingConfig
) -> np.ndarray:
    """The distribution the next token is drawn from, after every setting has had its say."""
    logits = logits.astype(np.float64)
    recent = previous_ids[-config.penalty_window :] if config.penalty_window > 0 else []
    logits = apply_repetition_penalty(logits, recent, config.repetition_penalty)
    if config.temperature == 0:
        probs = np.zeros_like(logits)
        probs[int(np.argmax(logits))] = 1.0
        return probs
    logits = apply_temperature(logits, config.temperature)
    logits = top_k_filter(logits, config.top_k)
    logits = top_p_filter(logits, config.top_p)
    return softmax(logits)


# endregion


# region: generate
def generate(
    logits_fn: LogitsFn,
    ids: Sequence[int],
    max_new_tokens: int,
    config: SamplingConfig,
    rng: np.random.Generator,
) -> list[int]:
    """Ask the model for logits, reshape them, draw one token, append it, repeat."""
    ids = list(ids)
    for _ in range(max_new_tokens):
        probs = next_token_probs(logits_fn(ids), ids, config)
        ids.append(int(rng.choice(len(probs), p=probs)))
    return ids


# endregion


def entropy_bits(probs: np.ndarray) -> float:
    """How undecided a distribution is, in bits. 0 = certain; log2(V) = uniform."""
    nonzero = probs[probs > 0]
    return float(-(nonzero * np.log2(nonzero)).sum())
