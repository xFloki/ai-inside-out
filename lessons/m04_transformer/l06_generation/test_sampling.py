import numpy as np
import pytest
import torch
from transformers.generation.logits_process import (
    RepetitionPenaltyLogitsProcessor,
    TemperatureLogitsWarper,
    TopKLogitsWarper,
    TopPLogitsWarper,
)

from lessons.common.seeds import make_rng
from lessons.m04_transformer.l06_generation.sampling import (
    SamplingConfig,
    apply_repetition_penalty,
    apply_temperature,
    entropy_bits,
    generate,
    next_token_probs,
    softmax,
    top_k_filter,
    top_p_filter,
)

# Four tokens with probabilities 0.5, 0.3, 0.15, 0.05: easy to follow by hand.
PROBS = np.array([0.5, 0.3, 0.15, 0.05])
LOGITS = np.log(PROBS)


def random_logits(seed: int, size: int = 65) -> np.ndarray:
    return make_rng(seed).normal(scale=2.0, size=size)


def test_temperature_reshapes_but_never_reorders():
    cold = softmax(apply_temperature(LOGITS, 0.5))
    hot = softmax(apply_temperature(LOGITS, 2.0))
    # T = 0.5 squares the probabilities and renormalizes: 0.25 / (0.25 + 0.09 + 0.0225 + 0.0025).
    assert cold[0] == pytest.approx(0.25 / 0.365)
    assert cold[0] > PROBS[0] > hot[0]
    assert cold[3] < PROBS[3] < hot[3]
    assert list(np.argsort(-cold)) == list(np.argsort(-hot)) == [0, 1, 2, 3]
    assert entropy_bits(cold) < entropy_bits(PROBS) < entropy_bits(hot)


def test_top_k_keeps_exactly_k_tokens():
    probs = softmax(top_k_filter(LOGITS, 2))
    assert probs == pytest.approx([0.625, 0.375, 0.0, 0.0])  # 0.5 and 0.3, renormalized
    assert np.array_equal(top_k_filter(LOGITS, 0), LOGITS)  # 0 switches it off


def test_top_p_keeps_the_smallest_set_that_reaches_p():
    # 0.5 alone is below 0.7, so the second token is needed: {0.5, 0.3}.
    assert softmax(top_p_filter(LOGITS, 0.7)) == pytest.approx([0.625, 0.375, 0.0, 0.0])
    # p = 0.4 is already covered by the first token.
    assert softmax(top_p_filter(LOGITS, 0.4)) == pytest.approx([1.0, 0.0, 0.0, 0.0])
    # p = 0.9 needs three tokens (0.5 + 0.3 = 0.8 is not enough).
    assert np.count_nonzero(softmax(top_p_filter(LOGITS, 0.9))) == 3


def test_top_p_adapts_to_the_distribution_and_top_k_does_not():
    confident = np.log(np.array([0.94, 0.03, 0.02, 0.01]))
    unsure = np.log(np.array([0.25, 0.25, 0.25, 0.25]))
    assert np.count_nonzero(softmax(top_p_filter(confident, 0.9))) == 1
    assert np.count_nonzero(softmax(top_p_filter(unsure, 0.9))) == 4
    assert np.count_nonzero(softmax(top_k_filter(confident, 2))) == 2


def test_repetition_penalty_lowers_seen_tokens_whatever_their_sign():
    logits = np.array([2.0, -1.0, 0.5, 0.0])
    out = apply_repetition_penalty(logits, [0, 1, 1], 2.0)
    assert out == pytest.approx([1.0, -2.0, 0.5, 0.0])
    assert np.array_equal(apply_repetition_penalty(logits, [], 2.0), logits)


def test_temperature_zero_is_greedy():
    probs = next_token_probs(LOGITS, [], SamplingConfig(temperature=0))
    assert probs == pytest.approx([1.0, 0.0, 0.0, 0.0])


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_each_filter_matches_hugging_face_transformers(seed):
    logits = random_logits(seed)
    scores = torch.tensor(logits)[None]
    history = [3, 7, 7, 12, 40]
    input_ids = torch.tensor([history])

    def close(ours, theirs):
        return np.allclose(softmax(ours), torch.softmax(theirs[0], -1).numpy(), atol=1e-9)

    assert close(apply_temperature(logits, 0.7), TemperatureLogitsWarper(0.7)(input_ids, scores))
    assert close(top_k_filter(logits, 5), TopKLogitsWarper(5)(input_ids, scores))
    for p in (0.3, 0.9, 0.99):
        assert close(top_p_filter(logits, p), TopPLogitsWarper(p)(input_ids, scores))
    assert close(
        apply_repetition_penalty(logits, history, 1.3),
        RepetitionPenaltyLogitsProcessor(1.3)(input_ids, scores),
    )


def test_pipeline_matches_hugging_face_order():
    logits = random_logits(5)
    history = [1, 2, 3, 3]
    config = SamplingConfig(temperature=0.8, top_k=20, top_p=0.9, repetition_penalty=1.2)
    input_ids, scores = torch.tensor([history]), torch.tensor(logits)[None]
    for step in (
        RepetitionPenaltyLogitsProcessor(1.2),
        TemperatureLogitsWarper(0.8),
        TopKLogitsWarper(20),
        TopPLogitsWarper(0.9),
    ):
        scores = step(input_ids, scores)
    expected = torch.softmax(scores[0], -1).numpy()
    assert np.allclose(next_token_probs(logits, history, config), expected, atol=1e-9)


def test_generate_is_seeded_and_respects_the_filters():
    def logits_fn(ids):
        return LOGITS  # a "model" that always answers the same

    config = SamplingConfig(top_k=2)
    a = generate(logits_fn, [0], 200, config, make_rng(0))
    b = generate(logits_fn, [0], 200, config, make_rng(0))
    assert a == b
    assert len(a) == 201
    assert set(a[1:]) == {0, 1}  # tokens 2 and 3 were ruled out
    # The draws follow the renormalized probabilities 0.625 / 0.375.
    assert a[1:].count(0) / 200 == pytest.approx(0.625, abs=0.08)
