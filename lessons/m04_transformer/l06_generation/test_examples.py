from pathlib import Path

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.m04_transformer.l06_generation.demo import report
from lessons.m04_transformer.l06_generation.examples import PROMPTS, SETTINGS, build_examples
from lessons.m04_transformer.l06_generation.sampling import next_token_probs
from lessons.m04_transformer.l06_generation.tiny_gpt import LESSON, TinyGPT
from lessons.m04_transformer.l06_generation.with_transformers import hf_next_token_probs


@pytest.fixture(scope="module")
def model() -> TinyGPT:
    return TinyGPT.load()


def settings_of(example: dict) -> dict[str, dict]:
    return {row["setting"]: row for row in example["settings"]}


def test_the_exported_examples_are_what_the_code_computes(model):
    assert read_json(LESSON, "examples")["examples"] == build_examples(model)


def test_top_p_adapts_to_the_model_and_top_k_does_not(model):
    """The claim of the lesson: top-k keeps 5 characters in both cases, top-p does not."""
    unsure, sure = (settings_of(example) for example in build_examples(model))
    assert unsure["top-k 5"]["in_play"] == sure["top-k 5"]["in_play"] == 5
    assert unsure["top-p 0.9"]["in_play"] > 2 * sure["top-p 0.9"]["in_play"]


def test_temperature_changes_how_sure_the_draw_is_but_not_the_order(model):
    for example in build_examples(model):
        rows = settings_of(example)
        assert rows["temperature 0.2"]["bits"] < rows["as the model said"]["bits"]
        assert rows["temperature 2.0"]["bits"] > rows["as the model said"]["bits"]
        order = [c["char"] for c in rows["as the model said"]["top"]]
        assert [c["char"] for c in rows["temperature 0.2"]["top"]] == order
        assert [c["char"] for c in rows["temperature 2.0"]["top"]] == order


def test_the_repetition_penalty_promotes_a_letter_that_was_not_used_yet(model):
    sure = settings_of(build_examples(model)[1])
    favorite = sure["repetition penalty 1.5"]["top"][0]["char"]
    assert favorite != sure["as the model said"]["top"][0]["char"]
    assert favorite not in PROMPTS["fairly sure"][-64:]


@pytest.mark.parametrize("setting", list(SETTINGS))
def test_every_setting_matches_hugging_face_transformers(model, setting):
    for prompt in PROMPTS.values():
        ids = model.encode(prompt)
        logits = model.logits(ids)
        ours = next_token_probs(logits, ids, SETTINGS[setting])
        theirs = hf_next_token_probs(logits, ids, SETTINGS[setting])
        np.testing.assert_allclose(ours, theirs, atol=1e-9)


def test_the_readme_shows_the_real_output():
    readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
    assert report() in readme, "README.md no longer matches the output of demo.py: paste it again"
