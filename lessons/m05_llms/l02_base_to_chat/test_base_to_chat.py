"""Tests for m05_llms/l02_base_to_chat. Fast and offline: see lessons/AGENTS.md.

The tests that concern real tokenizers read the committed export, so they need no download.
One test, marked ``slow`` and ``network``, runs a real tokenizer again and compares.
"""

from __future__ import annotations

import pytest

from lessons.common.export import read_json
from lessons.m05_llms.l02_base_to_chat import export
from lessons.m05_llms.l02_base_to_chat.base_to_chat import (
    IGNORE,
    TEMPLATES,
    assistant_mask,
    build_training_example,
    render,
    render_chatml,
    render_pieces,
)

MESSAGES = [
    {"role": "system", "content": "Be brief."},
    {"role": "user", "content": "Hi"},
]


def test_chatml_by_hand():
    expected = (
        "<|im_start|>system\nBe brief.<|im_end|>\n"
        "<|im_start|>user\nHi<|im_end|>\n"
        "<|im_start|>assistant\n"
    )
    assert render_chatml(MESSAGES) == expected


def test_generation_prompt_is_an_assistant_turn_left_open():
    closed = render_chatml(MESSAGES, add_generation_prompt=False)
    assert closed.endswith("<|im_end|>\n")
    assert render_chatml(MESSAGES) == closed + "<|im_start|>assistant\n"


def test_general_renderer_agrees_with_the_chatml_function():
    assert render(MESSAGES, TEMPLATES["qwen3"]) == render_chatml(MESSAGES)
    assert render(MESSAGES, TEMPLATES["smollm2"]) == render_chatml(MESSAGES)


def test_other_formats_by_hand():
    assert render(MESSAGES, TEMPLATES["phi3"]) == (
        "<|system|>\nBe brief.<|end|>\n<|user|>\nHi<|end|>\n<|assistant|>\n"
    )
    assert render(MESSAGES, TEMPLATES["tinyllama"]) == (
        "<|system|>\nBe brief.</s>\n<|user|>\nHi</s>\n<|assistant|>\n"
    )


def test_smollm2_adds_its_default_system_prompt_only_when_none_is_given():
    without = render(MESSAGES[1:], TEMPLATES["smollm2"])
    assert without.startswith("<|im_start|>system\nYou are a helpful AI assistant named SmolLM")
    assert "SmolLM" not in render(MESSAGES, TEMPLATES["smollm2"])
    assert render(MESSAGES[1:], TEMPLATES["qwen3"]).startswith("<|im_start|>user\n")


def test_pieces_join_into_the_rendered_string_and_know_their_origin():
    pieces = render_pieces(MESSAGES, TEMPLATES["phi3"])
    assert "".join(piece.text for piece in pieces) == render(MESSAGES, TEMPLATES["phi3"])
    assert [piece.part for piece in pieces[:4]] == ["header", "content", "end", "sep"]
    assert pieces[1].text == "Be brief."
    assert pieces[1].role == "system"
    assert pieces[-1].message == 2  # the generation prompt comes after messages 0 and 1
    assert pieces[-1].role == "assistant"


def test_loss_mask_grades_only_the_assistant_words_and_its_end_token():
    roles = ["user"] * 4 + ["assistant"] * 5
    parts = ["header", "content", "end", "sep", "header", "content", "content", "end", "sep"]
    assert assistant_mask(roles, parts) == [False] * 5 + [True, True, True, False]
    ids, labels = build_training_example([1, 20, 2, 3, 1, 30, 31, 2, 3], roles, parts)
    assert ids == [1, 20, 2, 3, 1, 30, 31, 2, 3]
    assert labels == [IGNORE] * 5 + [30, 31, 2, IGNORE]


# ------------------------------------------------- the committed export, as the page reads it


@pytest.fixture(scope="module")
def streams() -> dict:
    return read_json(export.LESSON, "streams")


def test_from_scratch_renderers_match_the_real_templates(streams):
    # `rendered` was checked against tokenizer.apply_chat_template when it was exported.
    for variant in streams["variants"].values():
        history, reply = variant["messages"][:-1], variant["messages"][-1]["content"]
        for key, stream in variant["streams"].items():
            template = TEMPLATES[key]
            assert stream["rendered"] == render(history, template) + reply + template.end


def test_token_texts_join_back_into_the_rendered_string(streams):
    for variant in streams["variants"].values():
        for stream in variant["streams"].values():
            assert "".join(token["text"] for token in stream["tokens"]) == stream["rendered"]


def test_special_tokens_are_the_markers_not_the_words(streams):
    tokens = streams["variants"]["system"]["streams"]["smollm2"]["tokens"]
    special = {token["text"] for token in tokens if token["special"]}
    assert special == {"<|im_start|>", "<|im_end|>"}
    assert all(token["part"] != "content" for token in tokens if token["special"])
    # TinyLlama writes its role markers as plain text; only </s> is one special token.
    tiny = streams["variants"]["system"]["streams"]["tinyllama"]["tokens"]
    assert {token["text"] for token in tiny if token["special"]} == {"</s>"}


def test_the_model_ends_its_own_turn(streams):
    for variant in streams["variants"].values():
        for steps in variant["generations"]:
            assert steps[-1]["text"] == "<|im_end|>"
            assert all(step["text"] != "<|im_end|>" for step in steps[:-1])
            for step in steps:
                assert step["top"][0]["id"] == step["id"]  # greedy: the top candidate was taken
                assert sum(candidate["p"] for candidate in step["top"]) <= 1.0001


def test_graded_tokens_are_exactly_what_the_model_generated(streams):
    for variant in streams["variants"].values():
        stream = variant["streams"]["smollm2"]
        graded = [token["id"] for token in stream["tokens"] if token["graded"]]
        generated = [step["id"] for steps in variant["generations"] for step in steps]
        assert graded == generated
        assert stream["n_graded"] == len(generated)


def test_the_same_conversation_is_a_different_stream_for_each_model(streams):
    by_template = streams["variants"]["system"]["streams"]
    lengths = {key: stream["n_tokens"] for key, stream in by_template.items()}
    assert len(set(lengths.values())) == len(lengths)
    smollm2 = [token["id"] for token in by_template["smollm2"]["tokens"]]
    qwen3 = [token["id"] for token in by_template["qwen3"]["tokens"]]
    assert smollm2 != qwen3  # the same ChatML text, other ids


def test_base_and_chat_models_behave_as_the_page_says():
    runs = {(r["model"], r["input"]): r for r in read_json(export.LESSON, "base_vs_chat")["runs"]}
    assert not runs["base", "raw"]["stopped"]  # a base model keeps writing
    assert not runs["base", "template"]["stopped"]
    assert runs["chat", "template"]["stopped"]  # the chat model answers and ends its turn
    assert "Paris" in runs["chat", "template"]["output"]
    assert runs["chat", "raw"]["output"] == "<|im_end|>"  # without its format: an empty reply


@pytest.mark.slow
@pytest.mark.network
def test_tokenizer_agrees_with_the_committed_export(streams):
    from transformers import AutoTokenizer

    from lessons.m05_llms.l02_base_to_chat.with_transformers import CHAT_MODEL

    tokenizer = AutoTokenizer.from_pretrained(CHAT_MODEL)
    variant = streams["variants"]["system"]
    history = variant["messages"][:-1]
    rendered = tokenizer.apply_chat_template(history, tokenize=False, add_generation_prompt=True)
    assert variant["streams"]["smollm2"]["rendered"].startswith(rendered)
