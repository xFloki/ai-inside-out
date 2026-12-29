import itertools

import numpy as np
import pytest

from lessons.m04_transformer.l06_generation.beam_search import (
    beam_search,
    log_softmax,
    sequence_log_prob,
)

# A three-token "model" where the greedy first step is a trap: after token 0 (p = 0.5)
# everything is spread thin, after token 1 (p = 0.4) token 2 is nearly certain.
FIRST = np.log(np.array([0.5, 0.4, 0.1]))
AFTER = {
    0: np.log(np.array([0.34, 0.33, 0.33])),
    1: np.log(np.array([0.05, 0.05, 0.9])),
    2: np.log(np.array([0.4, 0.3, 0.3])),
}


def logits_fn(ids):
    return FIRST if len(ids) == 1 else AFTER[ids[-1]]


def test_width_one_is_greedy_and_falls_into_the_trap():
    beams, _ = beam_search(logits_fn, [0], beam_width=1, max_new_tokens=2)
    tokens, score = beams[0]
    assert tokens == [0, 0]
    assert np.exp(score) == pytest.approx(0.5 * 0.34)


def test_width_two_finds_the_more_probable_sequence():
    beams, history = beam_search(logits_fn, [0], beam_width=2, max_new_tokens=2)
    tokens, score = beams[0]
    assert tokens == [1, 2]
    assert np.exp(score) == pytest.approx(0.4 * 0.9)
    assert len(history) == 2
    assert sum(c["kept"] for c in history[1]) == 2
    assert all(
        len(step) <= 2 * 2 for step in history
    )  # each beam proposes at most beam_width tokens


def test_beam_score_is_the_log_probability_of_the_sequence():
    beams, _ = beam_search(logits_fn, [0], beam_width=3, max_new_tokens=2)
    for tokens, score in beams:
        assert score == pytest.approx(sequence_log_prob(logits_fn, [0], tokens))
    scores = [score for _, score in beams]
    assert scores == sorted(scores, reverse=True)


def test_full_width_search_is_exact():
    """With beam_width = vocabulary size nothing is pruned at depth 2, so the result is the true best."""
    beams, _ = beam_search(logits_fn, [0], beam_width=3, max_new_tokens=2)
    best = max(
        itertools.product(range(3), repeat=2),
        key=lambda tokens: sequence_log_prob(logits_fn, [0], tokens),
    )
    assert beams[0][0] == list(best)


def test_log_softmax_normalises():
    assert np.exp(log_softmax(np.array([1.0, 2.0, 3.0]))).sum() == pytest.approx(1.0)
