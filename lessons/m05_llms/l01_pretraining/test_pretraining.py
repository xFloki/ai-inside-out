"""Tests for m05_llms/l01_pretraining. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import math

import numpy as np
import pytest
import torch

from lessons.common.export import read_json, write_json
from lessons.m05_llms.l01_pretraining import export
from lessons.m05_llms.l01_pretraining.gap import hold_back_blocks
from lessons.m05_llms.l01_pretraining.gpt import GPT, GPTConfig
from lessons.m05_llms.l01_pretraining.pretraining import (
    CharTokenizer,
    TrainConfig,
    bigram_loss,
    get_batch,
    lr_at,
    next_token_loss,
    split_data,
    train,
    uniform_loss,
    unigram_loss,
)
from lessons.m05_llms.l01_pretraining.train import known_spans, run, word_rate, words_of

# A text small enough to train on in a second, with enough structure to learn.
TEXT = "the cat sat on the mat. the dog sat on the log. " * 40
TINY = {"block_size": 16, "n_layer": 1, "n_head": 2, "d_model": 32}


def test_tokenizer_round_trip():
    tokenizer = CharTokenizer("hello world")
    assert tokenizer.vocab_size == 8  # " ", d, e, h, l, o, r, w
    assert tokenizer.decode(tokenizer.encode("hello")) == "hello"


def test_targets_are_the_inputs_moved_one_token():
    data = torch.arange(100)
    x, y = get_batch(data, block_size=8, batch_size=4, generator=torch.Generator().manual_seed(0))
    assert x.shape == y.shape == (4, 8)
    assert torch.equal(y, x + 1)  # in 0, 1, 2, ... the next token is always "this one plus 1"
    assert torch.equal(x[:, 1:], y[:, :-1])


def test_an_untrained_model_is_as_surprised_as_a_uniform_guess():
    torch.manual_seed(0)
    tokenizer = CharTokenizer(TEXT)
    model = GPT(GPTConfig(vocab_size=tokenizer.vocab_size, **TINY))
    data = torch.tensor(tokenizer.encode(TEXT))
    x, y = get_batch(data, 16, 32, torch.Generator().manual_seed(0))
    loss = next_token_loss(model(x), y).item()
    assert loss == pytest.approx(math.log(tokenizer.vocab_size), abs=0.2)


def test_loss_by_hand():
    # Two positions, vocabulary of 3. The model gives the true tokens 0.5 and 0.25:
    # loss = -(ln 0.5 + ln 0.25) / 2 = 1.0397
    probs = torch.tensor([[[0.5, 0.25, 0.25], [0.25, 0.5, 0.25]]])
    targets = torch.tensor([[0, 0]])
    assert next_token_loss(probs.log(), targets).item() == pytest.approx(1.0397, abs=1e-4)


def test_baselines_by_hand():
    # "abababab": a and b are equally frequent, and each is always followed by the other.
    ids = [0, 1] * 4
    assert uniform_loss(2) == pytest.approx(math.log(2))
    assert unigram_loss(ids, ids, 2) == pytest.approx(math.log(2))  # frequencies do not help
    # Bigram counts with add-one smoothing: a→b 4 + 1 of 6, b→a 3 + 1 of 5.
    expected = -(4 * math.log(5 / 6) + 3 * math.log(4 / 5)) / 7
    assert bigram_loss(ids, ids, 2) == pytest.approx(expected)
    assert bigram_loss(ids, ids, 2) < unigram_loss(ids, ids, 2)  # one token of context helps


def test_learning_rate_schedule():
    schedule = {"max_lr": 1.0, "warmup_steps": 10, "max_steps": 110}
    assert lr_at(0, **schedule) == pytest.approx(0.1)  # warmup starts low
    assert lr_at(9, **schedule) == pytest.approx(1.0)  # and reaches the peak
    assert lr_at(60, **schedule) == pytest.approx(0.55)  # halfway down the cosine
    assert lr_at(110, **schedule) == pytest.approx(0.1)  # ends at a tenth of the peak


def test_training_lowers_the_loss_below_the_bigram_baseline_on_a_tiny_text():
    torch.manual_seed(0)
    tokenizer = CharTokenizer(TEXT)
    ids = tokenizer.encode(TEXT)
    train_data, val_data = split_data(ids)
    model = GPT(GPTConfig(vocab_size=tokenizer.vocab_size, **TINY))
    config = TrainConfig(max_steps=150, warmup_steps=10, eval_every=50, batch_size=16)
    history = train(model, train_data, val_data, config)
    assert history["eval_steps"] == [0, 50, 100, 150]
    assert history["eval_val"][-1] < history["eval_val"][0] - 1.0
    n = len(train_data)
    assert history["eval_val"][-1] < bigram_loss(ids[:n], ids[n:], tokenizer.vocab_size)


def test_word_rate():
    assert word_rate("the cat xqz", {"the", "cat"}) == pytest.approx(2 / 3)
    assert word_rate("...", {"the"}) == 0.0
    assert words_of("I say that's a cat") == {"i", "say", "that", "a", "cat"}  # not the "s"
    assert known_spans("The cat xqz", {"the", "cat"}) == [[0, 3], [4, 7]]


def test_held_back_blocks_are_unseen_text_from_the_same_plays():
    trained, held = hold_back_blocks(torch.arange(100), block=5, every=10)
    assert held.tolist() == [*range(45, 50), *range(95, 100)]
    assert len(trained) + len(held) == 100
    assert not set(trained.tolist()) & set(held.tolist())


def tiny_run() -> dict:
    config = TrainConfig(max_steps=40, warmup_steps=5, eval_every=20, batch_size=8)
    return run(
        TEXT, TINY, config, checkpoints=(0, 20, 40), context="the cat sa", context_next="t",
        window="the cat sat", prompt="the", sample_chars=30,
    )  # fmt: skip


def test_build_on_a_tiny_run_is_reproducible(tmp_data_dir):
    first = export.build(tiny_run())
    second = export.build(tiny_run())
    first["config"].pop("seconds")
    second["config"].pop("seconds")
    assert first == second
    assert [c["step"] for c in first["checkpoints"]] == [0, 20, 40]
    for checkpoint in first["checkpoints"]:
        assert len(checkpoint["probs"]) == len(first["vocab"])
        assert sum(checkpoint["probs"]) == pytest.approx(1.0, abs=0.01)
        assert checkpoint["sample"].startswith("the")
        assert len(checkpoint["window_probs"]) == len(first["window"]) - 1
    path = write_json(export.LESSON, "training", first, seed=0, digits=4)
    again = path.read_bytes()
    write_json(export.LESSON, "training", second, seed=0, digits=4)
    assert path.read_bytes() == again


# ------------------------------------------------- the committed export, as the page reads it


def test_committed_export_tells_the_story_the_page_tells():
    data = read_json(export.LESSON, "training")
    checkpoints = data["checkpoints"]
    baselines = data["baselines"]
    assert checkpoints[0]["step"] == 0
    assert checkpoints[-1]["step"] == data["config"]["max_steps"]
    # Before training the model knows nothing: its loss is the uniform guess.
    assert checkpoints[0]["val_loss"] == pytest.approx(baselines["uniform"], abs=0.1)
    assert baselines["uniform"] == pytest.approx(math.log(data["config"]["vocab_size"]), abs=1e-3)
    assert baselines["uniform"] > baselines["unigram"] > baselines["bigram"]
    # After training it beats a model that only looks at one previous character.
    assert checkpoints[-1]["val_loss"] < baselines["bigram"] - 0.5
    # And it writes mostly real words, where the untrained model writes almost none.
    assert checkpoints[0]["word_rate"] < 0.2
    assert checkpoints[-1]["word_rate"] > 0.7
    # The fixed context: the right next character goes from 1 in 65 to the clear favorite.
    right = data["vocab"].index(data["context_next"])
    assert checkpoints[0]["probs"][right] < 0.05
    assert int(np.argmax(checkpoints[-1]["probs"])) == right
    for checkpoint in checkpoints:
        assert len(checkpoint["probs"]) == data["config"]["vocab_size"]
        assert sum(checkpoint["probs"]) == pytest.approx(1.0, abs=0.01)
    # The example window ends with the fixed context, so its last question is that prediction.
    assert data["window"] == data["context"] + data["context_next"]
    for checkpoint in checkpoints:
        assert checkpoint["window_probs"][-1] == pytest.approx(checkpoint["probs"][right], abs=1e-3)
        for start, end in checkpoint["known_spans"]:
            assert checkpoint["sample"][start:end].isalpha()
    assert len(data["steps"]) == len(data["train_loss"]) == len(data["lr"])
    assert len(data["eval_steps"]) == len(data["eval_val"]) == len(data["eval_train"])
