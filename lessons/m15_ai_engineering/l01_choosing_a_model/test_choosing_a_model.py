"""Tests for m15_ai_engineering/l01_choosing_a_model. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

from lessons.common.export import read_json
from lessons.m15_ai_engineering.l01_choosing_a_model import export
from lessons.m15_ai_engineering.l01_choosing_a_model.candidates import CANDIDATES
from lessons.m15_ai_engineering.l01_choosing_a_model.choosing_a_model import (
    Answer,
    Result,
    average_ms,
    cascade,
    choose,
    compare,
    measure,
    recorded,
    results,
)
from lessons.m15_ai_engineering.l01_choosing_a_model.messages import QUEUES, SETS, Message
from lessons.m15_ai_engineering.l01_choosing_a_model.prompt import EXAMPLES

MESSAGES = (Message("a", "billing"), Message("b", "shipping"), Message("c", "account"))
SMALL = [Answer("billing", 0.9, 10), Answer("billing", 0.4, 10), Answer("technical", 0.8, 10)]
LARGE = [Answer("billing", 0.9, 50), Answer("shipping", 0.9, 50), Answer("account", 0.9, 50)]


def test_measure_counts_right_answers_and_takes_the_typical_time():
    answers = [Answer("billing", 1, 10), Answer("shipping", 1, 20), Answer("", 1, 900)]
    assert measure("m", answers, MESSAGES, 500) == Result("m", 2, 20, 500)


def test_choose_takes_the_fastest_that_passes_not_the_best():
    small, middle, large = Result("s", 30, 1, 1), Result("m", 36, 2, 2), Result("l", 39, 3, 3)
    candidates = [large, small, middle]
    assert choose(candidates, bar=36) is middle
    assert choose(candidates, bar=39) is large
    assert choose(candidates, bar=39, max_memory_mb=2) is None


def test_compare_counts_the_messages_only_one_gets_right():
    assert compare(SMALL, LARGE, MESSAGES) == (0, 2)


def test_cascade_hands_over_the_unsure_and_pays_for_both():
    answers = cascade(SMALL, LARGE, threshold=0.5)
    # The second message is handed over. The third is wrong and sure, so it stays wrong.
    assert [a.queue for a in answers] == ["billing", "shipping", "technical"]
    assert average_ms(answers) == (10 + 60 + 10) / 3


def test_the_two_sets_are_balanced_and_never_appear_in_the_prompt():
    for messages in SETS.values():
        assert [sum(m.queue == q for m in messages) for q in QUEUES] == [10] * 4
    texts = [m.text for messages in SETS.values() for m in messages]
    assert len(set(texts)) == 80
    assert not any(text in EXAMPLES for text in texts)


def test_the_page_tells_the_story_the_recording_tells():
    data = recorded()
    assert set(data) == {c.id for c in CANDIDATES}
    plain, mixed = results(data, "plain"), results(data, "mixed")
    perfect = [m.right for p, m in zip(plain, mixed, strict=True) if p.right == 40]
    assert len(perfect) == 6
    assert min(perfect) == 30
    assert max(perfect) == 39
    assert choose(plain, 36).model == "Gemma 4 E2B"
    assert choose(mixed, 36).model == "Gemma 4 E4B"
    assert choose(mixed, 36, max_memory_mb=4000).model == "Qwen3.5 4B"
    assert choose(mixed, 36, max_memory_mb=2000) is None
    examples = {r.model: r.right for r in results(data, "plain", "examples")}
    assert examples["LFM3 1.7B"] == 9


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    files = [tmp_data_dir / export.LESSON / f"{name}.json" for name in ("models", "cascade")]
    first = [file.read_bytes() for file in files]
    export.main()
    assert [file.read_bytes() for file in files] == first
    curves = read_json(export.LESSON, "cascade")["curves"]
    gemma, qwen = curves["gemma-4-e2b-it"], curves["qwen3.5-0.8b"]
    large_ms = 1350
    assert (gemma[8]["handed"], gemma[8]["right"]) == (8, 38)
    assert gemma[8]["ms"] < large_ms
    assert next(step["ms"] for step in qwen if step["right"] >= 37) > large_ms
