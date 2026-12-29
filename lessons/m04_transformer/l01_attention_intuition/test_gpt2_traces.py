"""Checks on the GPT-2 attention data that the page shows.

The fast tests read the files already exported under web/public/data/, so they
need neither the model nor the network. The slow test reruns the model.
"""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json, read_tensors
from lessons.m04_transformer.l01_attention_intuition.export import LESSON
from lessons.m04_transformer.l01_attention_intuition.gpt2_traces import (
    PRESETS,
    SENTENCES,
    START,
    find_pair,
    quantize,
)


@pytest.fixture(scope="module")
def exported():
    return read_json(LESSON, "sentences"), read_tensors(LESSON, "attention")


def test_one_attention_array_per_sentence(exported):
    info, attention = exported
    assert [s["id"] for s in info["sentences"]] == [s.id for s in SENTENCES]
    for sentence in info["sentences"]:
        tokens = sentence["tokens"]
        assert tokens[0] == START
        assert attention[sentence["id"]].shape == (12, 12, len(tokens), len(tokens))


def test_every_row_is_a_distribution(exported):
    _, attention = exported
    for array in attention.values():
        weights = array / 255
        # 1/255 steps: a row of T rounded weights can be off by at most T/510.
        assert np.allclose(weights.sum(axis=-1), 1.0, atol=array.shape[-1] / 510)


def test_no_token_looks_ahead(exported):
    _, attention = exported
    for array in attention.values():
        size = array.shape[-1]
        future = np.triu(np.ones((size, size), dtype=bool), k=1)
        assert (array[:, :, future] == 0).all()


def test_presets_point_at_what_they_claim(exported):
    info, attention = exported
    by_id = {s["id"]: s for s in info["sentences"]}
    for preset, exported_preset in zip(PRESETS, info["presets"]):
        tokens = by_id[preset.sentence]["tokens"]
        source, target = find_pair(tokens, preset.source, preset.target)
        assert (exported_preset["source"], exported_preset["target"]) == (source, target)
        row = attention[preset.sentence][preset.layer, preset.head, source] / 255
        assert row.argmax() == target, preset.id
        assert row[target] > 0.6, preset.id
        assert row[target] == pytest.approx(exported_preset["weight"], abs=1 / 255)


def test_the_model_expects_mary(exported):
    info, _ = exported
    mary = next(s for s in info["sentences"] if s["id"] == "mary")
    assert mary["next"][0]["token"] == " Mary"
    assert mary["next"][0]["prob"] > 0.5


def test_quantize_keeps_weights_within_one_step():
    weights = np.array([0.0, 0.004, 0.5, 0.922, 1.0])
    assert np.abs(quantize(weights) / 255 - weights).max() <= 0.5 / 255


@pytest.mark.slow
@pytest.mark.network
def test_trace_reproduces_the_export(exported):
    from lessons.m04_transformer.l01_attention_intuition.gpt2_traces import load_gpt2, trace

    info, attention = exported
    model, tokenizer = load_gpt2()
    result = trace(model, tokenizer, SENTENCES[0].text)
    assert result["tokens"] == info["sentences"][0]["tokens"]
    assert np.array_equal(quantize(result["attention"]), attention[SENTENCES[0].id])

    # Claims of the page about layer 4, head 3. With "too wide" it still looks at "animal", because
    # it reads "it" before the ending. On another sentence it goes to the object, not the subject.
    wide = SENTENCES[0].text.replace("too tired", "too wide")
    for text, target in [(wide, " animal"), ("The boy kicked the ball and it", " ball")]:
        result = trace(model, tokenizer, text)
        row = result["attention"][4, 3, result["tokens"].index(" it")]
        assert result["tokens"][int(row.argmax())] == target
