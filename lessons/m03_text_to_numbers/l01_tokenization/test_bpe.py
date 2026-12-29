"""Tests for the from-scratch BPE: values worked out by hand, round trips, and GPT-2."""

from __future__ import annotations

from itertools import pairwise

import pytest

from lessons.common.export import read_json
from lessons.m03_text_to_numbers.l01_tokenization.bpe import (
    BPETokenizer,
    merge_pair,
    pretokenize,
    to_bytes,
    train_bpe,
)
from lessons.m03_text_to_numbers.l01_tokenization.compare import (
    char_tokens,
    gpt2_byte_order,
    gpt2_symbol_to_bytes,
    to_gpt2_ids,
    word_tokens,
)
from lessons.m03_text_to_numbers.l01_tokenization.export import (
    LESSON,
    TOY_CORPUS,
    merges_as_ids,
    merges_from_ids,
    trace_training,
)

TEXTS = [
    "Hello, world!",
    "It's 2026, isn't it?  Two  spaces\tand a tab.\n\nNew paragraph. ",
    "El pingüino pequeño comió muchísimas sardinas.",
    "我喜欢学习人工智能。",
    "I ❤️ tokens 😀👍",
    "",
]


@pytest.mark.parametrize("text", TEXTS)
def test_pretokenize_loses_nothing(text):
    assert "".join(pretokenize(text)) == text


def test_pretokenize_attaches_the_leading_space():
    assert pretokenize("Hello world, it's 42!") == ["Hello", " world", ",", " it", "'s", " 42", "!"]


def test_to_bytes_splits_a_character_into_its_utf8_bytes():
    assert to_bytes("hé") == [b"h", b"\xc3", b"\xa9"]


def test_merge_pair_goes_left_to_right_without_overlap():
    a, b = b"a", b"b"
    assert merge_pair([a, a, a], (a, a)) == [b"aa", a]
    assert merge_pair([a, b, a, b, b], (a, b)) == [b"ab", b"ab", b]
    assert merge_pair([a, b], (b, a)) == [a, b]


def test_first_merges_match_the_count_done_by_hand():
    # "es" and "st" both occur 9 times (6 x newest + 3 x widest); "es" is seen first.
    # After that merge "es"+"t" occurs 9 times and nothing else comes close.
    merges = train_bpe(TOY_CORPUS, num_merges=4)
    assert merges == [(b"e", b"s"), (b"es", b"t"), (b"l", b"o"), (b"lo", b"w")]


def test_training_stops_when_nothing_is_left_to_merge():
    merges = train_bpe("aaaa", num_merges=10)
    assert merges == [(b"a", b"a"), (b"aa", b"aa")]


def test_token_ids_follow_the_merge_order():
    tokenizer = BPETokenizer(train_bpe(TOY_CORPUS, num_merges=8))
    assert tokenizer.encode("a") == [97]  # a single byte keeps its byte value
    assert tokenizer.vocab[256] == b"es"  # merge 0 creates id 256
    assert tokenizer.encode("lowest") == [259, 257]  # "low" + "est"
    assert len(tokenizer.vocab) == 256 + 8


@pytest.mark.parametrize("text", TEXTS)
def test_decode_undoes_encode_for_any_text(text):
    tokenizer = BPETokenizer(train_bpe(TOY_CORPUS + " ".join(TEXTS), num_merges=30))
    assert tokenizer.decode(tokenizer.encode(text)) == text


def test_more_merges_never_need_more_tokens():
    text = TOY_CORPUS
    merges = train_bpe(text, num_merges=12)
    lengths = [len(BPETokenizer(merges[:k]).encode(text)) for k in range(len(merges) + 1)]
    assert lengths[0] == len(text.encode("utf-8"))
    assert all(later <= earlier for earlier, later in pairwise(lengths))
    assert lengths[-1] < lengths[0] / 3


def test_trace_matches_train_bpe_and_counts_tokens():
    trace = trace_training(TOY_CORPUS, num_merges=12)
    merges = train_bpe(TOY_CORPUS, num_merges=12)
    assert trace["merges"] == merges
    assert trace["steps"][0]["count"] == 9
    for k, step in enumerate(trace["steps"], start=1):
        assert step["tokens"] == len(BPETokenizer(merges[:k]).encode(TOY_CORPUS))


def test_merges_survive_the_trip_through_ids():
    merges = train_bpe(TOY_CORPUS, num_merges=12)
    ids = merges_as_ids(merges)
    assert ids[0] == [ord("e"), ord("s")]
    assert ids[1] == [256, ord("t")]
    assert merges_from_ids(ids) == merges


def test_baselines():
    assert char_tokens("to be") == ["t", "o", " ", "b", "e"]
    assert word_tokens("To be, or not.") == ["To", "be", ",", "or", "not", "."]


def test_gpt2_alphabet():
    order = gpt2_byte_order()
    assert sorted(order) == list(range(256))
    assert order[0] == ord("!")  # GPT-2's token 0 is "!"
    assert gpt2_symbol_to_bytes("Ġthe") == b" the"
    assert gpt2_symbol_to_bytes("Ċ") == b"\n"


def test_our_encoder_with_gpt2_merges_gives_gpt2_ids():
    """The exported merge table is GPT-2's; the expected ids came from the real tokenizer."""
    data = read_json(LESSON, "gpt2_bpe")
    assert len(data["merges"]) == 50_000
    assert data["byte_order"] == gpt2_byte_order()
    tokenizer = BPETokenizer(merges_from_ids(data["merges"]))
    for check in data["checks"]:
        assert to_gpt2_ids(tokenizer.encode(check["text"])) == check["ids"], check["text"]
    assert to_gpt2_ids(tokenizer.encode("Hello world")) == [15496, 995]


def test_exported_shakespeare_tokenizer_compresses():
    data = read_json(LESSON, "shakespeare_bpe")
    curve = data["curve"]
    assert curve[0]["tokens"] == data["corpus_chars"]  # ASCII text: one byte per character
    assert [point["tokens"] for point in curve] == sorted(
        (point["tokens"] for point in curve), reverse=True
    )
    tokenizer = BPETokenizer(merges_from_ids(data["merges"]))
    assert tokenizer.decode(tokenizer.encode("To be, or not to be")) == "To be, or not to be"
    assert len(tokenizer.encode(" the")) == 1
