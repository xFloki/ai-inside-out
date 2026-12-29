"""Tests for m04_transformer/l08_kv_cache. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import json

import numpy as np
import pytest

from lessons.m04_transformer.l08_kv_cache import chat, export, kv_cache
from lessons.m04_transformer.l08_kv_cache.gpt import forward, generate_without_cache, load_gpt
from lessons.m04_transformer.l08_kv_cache.kv_cache import (
    BEFORE,
    EDITS,
    cache_bytes,
    empty_cache,
    generate,
    read,
    reuse,
    surviving,
    tokens_read,
)


@pytest.fixture(scope="module")
def gpt():
    p, info = load_gpt()
    return p, info["config"]["n_head"], lambda text: [info["vocab"].index(ch) for ch in text]


def test_one_letter_at_a_time_gives_the_logits_of_the_plain_model(gpt):
    p, n_head, encode = gpt
    ids = encode("ROMEO:\nIs the day")
    expected = forward(p, ids, n_head)
    cache = empty_cache(p)
    for t, token in enumerate(ids):
        assert np.allclose(read(p, [token], cache, n_head), expected[t], atol=1e-3)
    assert cache[0]["k"].shape == (len(ids), 128)


def test_the_plain_model_is_the_one_of_build_a_gpt(gpt):
    """The likeliest next characters after two prompts, as that lesson exports them."""
    p, n_head, encode = gpt
    vocab = load_gpt()[1]["vocab"]
    for example in load_gpt()[1]["examples"]:
        probs = np.exp(forward(p, encode(example["prompt"]), n_head)[-1])
        probs /= probs.sum()
        assert vocab[int(probs.argmax())] == example["top"][0]["char"]
        assert probs.max() == pytest.approx(example["top"][0]["prob"], abs=2e-3)


def test_the_cache_does_not_change_the_text(gpt):
    p, n_head, encode = gpt
    prompt = encode("ROMEO:\n")
    slow = generate_without_cache(p, prompt, 40, n_head)
    assert generate(p, prompt, 40, n_head) == slow


def test_tokens_read_by_hand():
    assert tokens_read(4, 3, cached=False) == 4 + 5 + 6
    assert tokens_read(4, 3, cached=True) == 4 + 1 + 1


def test_what_survives_an_edit(gpt):
    p, n_head, encode = gpt
    before = encode(BEFORE)

    more = surviving(p, before, encode(EDITS["one letter more"]), n_head)
    assert more[:, :-1].all()
    assert not more[:, -1].any()

    changed = surviving(p, before, encode(EDITS["one letter changed"]), n_head)
    at = 3  # "be" became "me"
    assert changed[:, :at].all()
    assert changed[0, at + 1 :].all()  # block 1 only knows the letter and its place
    assert not changed[1:, at:].any()  # later blocks have already looked at the changed letter

    assert not surviving(p, before, encode(EDITS["first letter dropped"]), n_head).any()


def test_without_the_causal_mask_one_letter_more_spoils_everything(gpt, monkeypatch):
    p, n_head, encode = gpt
    monkeypatch.setattr(kv_cache, "is_future", lambda n, m: np.zeros((n, m), dtype=bool))
    more = surviving(p, encode(BEFORE), encode(EDITS["one letter more"]), n_head)
    assert more[0, :-1].all()
    assert not more[1:].any()


def test_a_reused_cache_answers_like_a_fresh_one(gpt):
    p, n_head, encode = gpt
    before, after = encode(BEFORE), encode("To be, or not to see")
    cache = empty_cache(p)
    read(p, before, cache, n_head)
    unread = reuse(cache, before, after)
    assert len(unread) == 3  # "see"
    fresh = read(p, after, empty_cache(p), n_head)
    assert np.allclose(read(p, unread, cache, n_head), fresh, atol=1e-3)


def test_the_same_text_still_reads_its_last_token(gpt):
    p, n_head, encode = gpt
    cache = empty_cache(p)
    read(p, encode(BEFORE), cache, n_head)
    assert reuse(cache, encode(BEFORE), encode(BEFORE)) == encode("e")


def test_memory_formula_matches_the_recorded_cache():
    chat_log = json.loads(chat.FILE.read_text(encoding="utf-8"))
    shape = chat_log["shape"]
    for turn in chat_log["turns"]:
        assert turn["same_first_token"]
        assert turn["cache_bytes"] == cache_bytes(
            turn["cached_tokens"],
            n_layer=shape["n_layer"],
            n_kv_head=shape["n_kv_head"],
            d_head=shape["d_head"],
            size=shape["bytes_per_number"],
        )


def test_the_library_cache_by_hand_matches_generate():
    """A tiny random model of the same family, so nothing is downloaded."""
    torch = pytest.importorskip("torch")
    from transformers import LlamaConfig, LlamaForCausalLM

    torch.manual_seed(0)
    config = LlamaConfig(
        vocab_size=50,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=2,
        num_attention_heads=4,
        eos_token_id=None,
    )
    model = LlamaForCausalLM(config).eval()
    prompt = [3, 14, 15, 9]
    slow = list(prompt)
    for _ in range(8):
        slow.append(chat.next_token(model, slow))  # no cache: reads everything each time
    assert chat.write(model, prompt, 8) == slow[4:]


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    files = [tmp_data_dir / export.LESSON / f"{name}.json" for name in ("race", "edits", "chat")]
    first = [f.read_bytes() for f in files]
    export.main()
    assert [f.read_bytes() for f in files] == first
