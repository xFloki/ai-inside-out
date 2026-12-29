import numpy as np

from lessons.common.export import read_json
from lessons.m04_transformer.l06_generation.tail import LENGTH, TEXTS, word_groups, write_and_mark
from lessons.m04_transformer.l06_generation.tiny_gpt import LESSON


class TwoFaces:
    """A stand-in model: character 0 has 95%, character 1 has 5%."""

    def logits(self, ids):
        return np.log([0.95, 0.05])

    def decode(self, ids):
        return "".join("ab"[i] for i in ids)


def test_only_the_unlikely_character_is_marked():
    text, in_tail = write_and_mark(TwoFaces(), [0], 200, 0.9, np.random.default_rng(0))
    assert "b" in text
    assert in_tail.tolist() == [ch == "b" for ch in text]


def test_words_are_sorted_by_whether_they_hold_a_marked_character():
    text = "the kinx is here now"
    in_tail = np.array([ch == "x" for ch in text])
    groups = word_groups(text, in_tail, {"the", "is", "here"})
    assert groups["with_tail"] == [False]  # kinx
    assert groups["without_tail"] == [True, True, True]  # "now" touches the end, so it is left out
    assert groups["after_tail"] == [True]  # is


def test_an_unlikely_character_breaks_its_own_word_and_not_the_next_one():
    """What the page says about the tail, checked on the exported measurement."""
    tail = read_json(LESSON, "tail")
    words = tail["words"]
    assert tail["characters"] == TEXTS * LENGTH
    assert words["with_tail"]["real"] < 0.85
    assert words["without_tail"]["real"] > 0.95
    assert words["after_tail"]["real"] > 0.95
