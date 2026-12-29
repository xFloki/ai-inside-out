"""Offline tests: toy stories, a tiny model, and the files the page loads."""

from __future__ import annotations

import json
import math

import numpy as np
import pytest
import torch

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import make_rng, seed_everything
from lessons.m13_capstones.c03_train_your_own_llm import evaluate, export
from lessons.m13_capstones.c03_train_your_own_llm.data import clean, split
from lessons.m13_capstones.c03_train_your_own_llm.inference import (
    Session,
    dequantize,
    quantize,
    sample,
    write,
)
from lessons.m13_capstones.c03_train_your_own_llm.model import GPT, GPTConfig, n_params
from lessons.m13_capstones.c03_train_your_own_llm.tokenizer import Tokenizer, train_bpe
from lessons.m13_capstones.c03_train_your_own_llm.train import (
    MAX_LR,
    MIN_LR,
    get_batch,
    learning_rate,
    pack,
    train,
)

TINY = GPTConfig(vocab_size=60, block_size=16, n_layer=2, n_head=2, d_model=16)
STORIES = ["Tom saw a cat. The cat saw Tom.", "The dog sat. Tom sat.", "A cat sat on the mat."]


@pytest.fixture
def tokenizer() -> Tokenizer:
    return Tokenizer(*train_bpe(STORIES, 32))


def exported_model():
    info = read_json(export.LESSON, "model")
    name = f"step_{info['checkpoints'][-1]:05d}"
    ints, scales = read_tensors(export.LESSON, name), read_tensors(export.LESSON, f"{name}_scales")
    params = {key: dequantize(ints[key], scales[key]) for key in ints}
    return info, params, Tokenizer(list(info["alphabet"]), info["merges"])


def test_cleaning_drops_short_odd_and_repeated_stories():
    good = "Once there was a cat. " * 6
    raw = "<|endoftext|>".join(
        [good, "too short", good, good + "漢字", good.replace("cat", "“dog”")]
    )
    stories, report = clean(raw)
    assert report == {"raw": 5, "too_short": 1, "odd_characters": 1, "duplicates": 1, "kept": 2}
    assert '"dog"' in stories[1]  # curly quotes become plain ones


def test_no_story_is_on_both_sides_of_the_split():
    train_side, val_side = split([f"story {i}" for i in range(50)], n_val=10)
    assert len(val_side) == 10
    assert not set(train_side) & set(val_side)


def test_the_first_merge_joins_the_most_frequent_pair_and_text_survives(tokenizer):
    assert tokenizer.merges[0] == ("a", "t")  # cat, sat, mat
    for story in STORIES:
        assert tokenizer.decode(tokenizer.encode(story)) == story
    assert len(tokenizer.encode(STORIES[0])) < len(STORIES[0])


def test_every_story_ends_with_token_zero_and_targets_are_shifted(tokenizer):
    ids = pack(STORIES, tokenizer)
    assert (ids == 0).sum() == len(STORIES)
    x, y = get_batch(ids, 8, 4, make_rng(0))
    assert torch.equal(x[:, 1:], y[:, :-1])


def test_learning_rate_warms_up_and_glides_down():
    rates = [learning_rate(step, 1000) for step in range(1001)]
    assert max(rates) == pytest.approx(MAX_LR)
    assert rates[-1] == pytest.approx(MIN_LR)


def test_the_output_layer_shares_the_embedding_table():
    config = GPTConfig()
    total = n_params(GPT(config))
    assert 1.9e6 < total < 2.1e6
    assert config.vocab_size * config.d_model == 196_608  # what a second table would cost


def test_numpy_session_matches_pytorch():
    seed_everything(0)
    model = GPT(TINY).eval()
    params = {name: tensor.numpy() for name, tensor in model.state_dict().items()}
    ids = [0, 5, 9, 3, 7]
    session = Session(params, TINY.n_head)
    ours = np.stack([session.step(token) for token in ids])
    with torch.no_grad():
        theirs = model(torch.tensor([ids]))[0].numpy()
    assert np.allclose(ours, theirs, atol=1e-5)


def test_int8_rounding_is_at_most_half_a_step():
    table = make_rng(0).normal(size=(5, 40)).astype(np.float32)
    ints, scale = quantize(table)
    assert ints.dtype == np.int8
    assert np.all(np.abs(dequantize(ints, scale) - table) <= scale[:, None] * 0.5 + 1e-6)


def test_sampling_follows_temperature_and_top_p():
    logits = np.log([0.6, 0.3, 0.1])
    assert sample(logits, 0, 1, 0.99) == 0
    picks = [sample(logits, 1.0, 0.8, u) for u in np.linspace(0, 0.999, 1000)]
    assert set(picks) == {0, 1}  # the third token is outside the group that reaches 80%
    assert np.mean(np.array(picks) == 0) == pytest.approx(0.6 / 0.9, abs=0.01)


def test_a_tiny_model_learns(tokenizer, tmp_path):
    ids = pack(STORIES * 20, tokenizer)
    config = GPTConfig(len(tokenizer.vocab), 16, 1, 2, 16)
    log = train(config, ids, ids, tmp_path, max_steps=200, checkpoint_steps=(0, 200))
    first, last = log["evals"][0]["val_loss"], log["evals"][-1]["val_loss"]
    assert first == pytest.approx(math.log(len(tokenizer.vocab)), abs=0.3)
    assert last < first - 0.5


def test_a_corpus_that_is_too_small_says_so():
    with pytest.raises(ValueError, match="lower N_VAL"):
        split(["a", "b", "c"], n_val=1000)


def test_unknown_characters_are_left_out(tokenizer):
    assert tokenizer.encode("cat @ §") == tokenizer.encode("cat  ")


def test_paired_endings_cannot_be_won_by_length_or_by_a_favorite_word():
    _, _, trained = exported_model()
    for _, _, right, wrong in evaluate.PAIRS:
        assert len(trained.encode(right)) == len(trained.encode(wrong)), (right, wrong)
    twins = [pair for pair in evaluate.PAIRS if pair[0] in ("who is who", "one step of thinking")]
    for one, other in zip(twins[::2], twins[1::2], strict=True):
        assert (one[2], one[3]) == (other[3], other[2])


def test_copy_detector_finds_the_shared_run():
    detector = evaluate.CopyDetector(["the red fox ran over the green hill today"])
    assert detector.longest_run("Then the red fox ran over a hill") == [
        "the",
        "red",
        "fox",
        "ran",
        "over",
    ]
    assert detector.longest_run("nothing in common here") == []


def test_repeated_share_counts_loops():
    assert evaluate.repeated_share("one two three four five six") == 0
    assert evaluate.repeated_share("a b c d a b c d a b c d") > 0.5


def test_exported_model_reproduces_its_reference():
    info, params, tokenizer = exported_model()
    reference = info["reference"]
    assert [0, *tokenizer.encode(reference["prompt"])] == reference["ids"]
    written = write(params, info["config"]["n_head"], reference["ids"], 40, temperature=0)
    assert tokenizer.decode(written) == reference["greedy"]


def test_what_the_page_says_about_the_run():
    run = read_json(export.LESSON, "run")
    losses = [entry["val_loss"] for entry in run["evals"]]
    assert losses[0] == pytest.approx(math.log(1024), abs=0.3)  # before training: a blind guess
    assert losses[-1] < 0.35 * losses[0]
    evaluation = read_json(export.LESSON, "evaluation")
    order = [evaluation["losses"][name] for name in ("uniform", "unigram", "bigram", "gpt")]
    assert order == sorted(order, reverse=True)
    assert json.dumps(evaluation)


def test_swapped_names_give_a_favorite_word_exactly_half(monkeypatch):
    likes = {name: rank for rank, name in enumerate(evaluate.NAMES)}
    monkeypatch.setattr(
        evaluate, "log_probability", lambda model, tokenizer, beginning, ending: likes[ending[1:]]
    )
    for row in evaluate.swap_names(None, None).values():
        assert (row["right"], row["both"], row["of"]) == (36, 0, 72)
