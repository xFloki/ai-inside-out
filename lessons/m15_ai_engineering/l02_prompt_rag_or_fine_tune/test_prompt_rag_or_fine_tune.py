"""Tests for "Prompt, RAG or fine-tune". Offline: they use the committed recording, never the model."""

from __future__ import annotations

import json

import numpy as np
import pytest

from lessons.common.data import lesson_dir
from lessons.common.export import read_json
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.experiment import score, stale
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.helpdesk import (
    CHANGES,
    FACTS,
    GENERAL,
    TOPICS,
    facts_after_change,
    is_right,
)
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.methods import (
    LONG_SYSTEM,
    SHORT_SYSTEM,
    LoRALinear,
    build_messages,
    parse_reply,
    retrieve,
    training_target,
)

LESSON = "m15_ai_engineering/l02_prompt_rag_or_fine_tune"


def test_the_help_desk_is_complete_and_consistent():
    assert len(FACTS) == 30
    assert len({f.id for f in FACTS}) == 30
    assert {f.topic for f in FACTS} <= set(TOPICS)
    assert set(CHANGES) <= {f.id for f in FACTS}
    assert len(GENERAL) == 20
    for fact in FACTS:
        assert fact.question != fact.paraphrase
        assert is_right(fact.text, fact.answers), fact.id  # the help page holds its own answer


def test_answers_match_whole_words_only():
    assert is_right("It costs 18 dollars.", ("18",))
    assert not is_right("It costs 118 dollars.", ("18",))
    assert is_right("That is $5 per hour.", ("$5",))
    assert not is_right("It is done.", ("one",))


def test_the_change_moves_six_answers_and_keeps_the_questions():
    after = {f.id: f for f in facts_after_change()}
    for fact in FACTS:
        new = after[fact.id]
        assert new.question == fact.question
        if fact.id in CHANGES:
            assert not is_right(new.text, fact.answers), fact.id  # the old answer is gone
            assert is_right(new.text, new.answers)
        else:
            assert new == fact


def test_each_method_sends_what_the_page_says():
    facts = FACTS[:3]
    prompt = build_messages("prompt", "Hi?")
    assert prompt == [
        {"role": "system", "content": LONG_SYSTEM},
        {"role": "user", "content": "Hi?"},
    ]
    rag = build_messages("rag", "Hi?", facts)[0]["content"]
    assert all(f.text in rag for f in facts)
    assert build_messages("fine_tune", "Hi?")[0]["content"] == SHORT_SYSTEM
    with pytest.raises(ValueError, match="unknown method"):
        build_messages("magic", "Hi?")


def test_the_house_format_is_checked_strictly():
    good = parse_reply('{"topic": "rentals", "reply": "18 dollars a day."}')
    assert good["valid"]
    assert good["reply"] == "18 dollars a day."
    assert not parse_reply('{"topic": "reparations", "reply": "Call us."}')["valid"]  # not a topic
    assert not parse_reply('```json\n{"topic": "rentals", "reply": "x"}\n```')["valid"]
    assert parse_reply('{"topic": "repairs", "reply": "Please contact the shop."}')["declines"]
    fact = FACTS[0]
    assert json.loads(training_target(fact)) == {"topic": fact.topic, "reply": fact.text}


def test_retrieve_returns_the_closest_rows_first():
    rows = np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]])
    assert retrieve(np.array([0.0, 1.0]), rows, k=2) == [1, 2]


def test_lora_starts_as_no_change_and_trains_only_its_two_matrices():
    torch = pytest.importorskip("torch")
    base = torch.nn.Linear(6, 4)
    lora = LoRALinear(base, rank=2, alpha=4.0, generator=torch.Generator().manual_seed(0))
    x = torch.randn(3, 6)
    assert torch.equal(lora(x), base(x))  # B is zero, so the product adds nothing yet
    assert not base.weight.requires_grad
    lora(x).sum().backward()
    assert lora.B.grad is not None
    assert base.weight.grad is None
    assert lora.A.numel() + lora.B.numel() == 2 * 6 + 4 * 2


def test_score_counts_right_wrong_and_format():
    fact = FACTS[2]  # 18 dollars a day
    rows = [
        {
            "fact": fact.id,
            "wording": "question",
            "output": '{"topic": "rentals", "reply": "18 dollars."}',
        },
        {"fact": fact.id, "wording": "paraphrase", "output": "It costs 25 dollars."},
    ]
    s = score(rows, FACTS)
    assert s["question"] == {"n": 1, "right": 1, "wrong": 0, "format": 1, "found": 0}
    assert s["paraphrase"] == {"n": 1, "right": 0, "wrong": 1, "format": 0, "found": 0}
    changed = stale([{"fact": "rent-day", "output": "It is 18 dollars."}])
    assert changed == {"n": 1, "new": 0, "old": 1}


def test_committed_data_shows_what_the_page_claims():
    data = read_json(LESSON, "helpdesk")
    methods = {m["id"]: m for m in data["summary"]["methods"]}
    assert data["summary"]["model"] == "Qwen/Qwen3-0.6B"
    for m in methods.values():
        assert m["question"]["n"] == m["paraphrase"]["n"] == 30
    assert len(data["replies"]["rag"]) == 60

    def right(method):
        return methods[method]["question"]["right"], methods[method]["paraphrase"]["right"]

    # The table on the page: right answers out of 30, trained wording then new wording.
    assert right("prompt") == (4, 3)
    assert right("whole_page") == (29, 26)
    assert right("rag") == (29, 25)
    assert right("fine_tune") == (30, 11)
    assert right("fine_tune_rag") == (27, 14)
    assert right("careful_fine_tune") == (17, 8)
    assert right("careful_fine_tune_rag") == (30, 24)
    # Retrieval found the right fact 30 and 25 times; every new-wording miss of RAG is a retrieval miss.
    assert methods["rag"]["question"]["found"] == 30
    assert methods["rag"]["paraphrase"]["found"] == 25
    missed = [r for r in data["replies"]["rag"] if r["wording"] == "paraphrase" and not r["right"]]
    assert all(r["fact"] not in r["retrieved"] for r in missed)
    assert len(missed) == 5
    assert sum(not r["right"] for r in data["replies"]["rag"]) == 6  # "five of RAG's six"
    # The house format, out of 60 replies, and the prompt lengths.
    assert {
        m: methods[m]["question"]["format"] + methods[m]["paraphrase"]["format"] for m in methods
    } == {
        "prompt": 51,
        "whole_page": 44,
        "rag": 46,
        "fine_tune": 60,
        "fine_tune_rag": 60,
        "careful_fine_tune": 54,
        "careful_fine_tune_rag": 60,
    }
    assert [methods[m]["prompt_tokens"] for m in ("prompt", "whole_page", "rag", "fine_tune")] == [
        91,
        607,
        148,
        39,
    ]
    # After the change: new answer, old answer, out of 12.
    changed = {
        m: (methods[m]["changed"]["new"], methods[m]["changed"]["old"])
        for m in methods
        if "changed" in methods[m]
    }
    assert changed == {
        "whole_page": (12, 0),
        "rag": (11, 0),
        "fine_tune": (0, 9),
        "fine_tune_rag": (3, 1),
        "careful_fine_tune": (0, 4),
        "careful_fine_tune_rag": (11, 0),
    }
    general = data["summary"]["general"]
    assert (general["base"], general["fine_tuned"], general["careful"]) == (20, 6, 11)
    assert (general["shop_format"], general["careful_shop_format"]) == (20, 0)
    assert data["summary"]["training"]["trainable"] == 2_293_760
    record = json.loads((lesson_dir(LESSON) / "recorded" / "qwen3_0_6b.json").read_text())
    first = {r["question"]: r["output"] for r in record["parts"]["general_fine_tuned"]}
    assert "Lake Mirren" in first["What is the capital of France?"]
    careful = {r["question"]: r["output"] for r in record["parts"]["careful_general_fine_tuned"]}
    assert "24 days" in careful["How many days are there in a week?"]
    flat = [
        r
        for r in data["replies"]["fine_tune"]
        if r["fact"] == "flat" and r["wording"] == "paraphrase"
    ]
    assert "25 dollars" in flat[0]["output"]


def test_readme_shows_the_real_output_of_experiment(capsys):
    from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune import experiment

    experiment.main()
    printed = capsys.readouterr().out.strip()
    readme = (lesson_dir(LESSON) / "README.md").read_text()
    assert printed in readme
