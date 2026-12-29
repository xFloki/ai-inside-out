"""Tests for m05_llms/l07_evaluation. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

from collections import Counter

import numpy as np
import pytest
import torch
from torch import nn

from lessons.common.export import read_json
from lessons.common.llm import ScriptedLLM
from lessons.m05_llms.l07_evaluation import export
from lessons.m05_llms.l07_evaluation.evaluation import (
    bootstrap_interval,
    correct_answers,
    evaluate,
    expected_calibration_error,
    option_log_probs,
    paired_bootstrap,
    reliability_bins,
)
from lessons.m05_llms.l07_evaluation.judge import (
    contains_match,
    exact_match,
    judge,
    judge_agreement,
    normalize,
)
from lessons.m05_llms.l07_evaluation.tasks import CAPITALS, build_benchmark, chance_level


def test_benchmark_is_what_it_says():
    questions = build_benchmark()
    assert len(questions) == 200
    assert Counter(q.task for q in questions) == dict.fromkeys(
        ["capitals", "antonyms", "categories", "agreement", "arithmetic"], 40
    )
    assert build_benchmark() == questions  # the same questions on every run
    for q in questions:
        assert len(set(q.options)) == len(q.options)
        assert all(option.startswith(" ") for option in q.options)
        assert 0 <= q.answer < len(q.options)
    assert len({q.prompt for q in questions}) == 200  # nothing is asked twice
    france = questions[0]
    assert france.prompt == "The capital of France is"
    assert france.options[france.answer] == " Paris"
    assert set(france.options) == {f" {city}" for city in CAPITALS["France"]}
    for q in questions[160:]:  # arithmetic: the marked answer is the real sum
        a, b = (int(x) for x in q.prompt.rstrip(" =").split(" + "))
        assert q.options[q.answer] == f" {a + b}"
    # Four tasks have 4 options (chance 25%), grammar has 2 (chance 50%).
    assert chance_level("agreement", questions) == 0.5
    assert chance_level(None, questions) == pytest.approx(0.3)


class CharTokenizer:
    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]:
        return [ord(c) % 50 for c in text]


class TinyLM(nn.Module):
    """A causal toy model: the logits at a position depend on the tokens up to it."""

    def __init__(self) -> None:
        super().__init__()
        torch.manual_seed(0)
        self.emb = nn.Embedding(50, 16)
        self.out = nn.Linear(16, 50)

    def forward(self, ids: torch.Tensor):
        hidden = self.emb(ids).cumsum(dim=1)  # (batch, time, 16): a running sum, so causal
        return type("Output", (), {"logits": self.out(hidden)})


def test_option_log_probs_by_hand():
    model, tokenizer = TinyLM(), CharTokenizer()
    prompt, options = "2 + 2 =", [" 4", " 22", " five"]
    scores = option_log_probs(model, tokenizer, prompt, options)
    for option, score in zip(options, scores):
        ids = tokenizer.encode(prompt + option)
        logits = model(torch.tensor([ids])).logits[0].detach()
        logp = torch.log_softmax(logits.double(), dim=-1)
        by_hand = sum(float(logp[t - 1, ids[t]]) for t in range(len(prompt), len(ids)))
        assert score == pytest.approx(by_hand)  # batching and padding change nothing
    assert all(score < 0 for score in scores)
    per_token = option_log_probs(model, tokenizer, prompt, options, per_token=True)
    assert per_token == pytest.approx([s / len(o) for s, o in zip(scores, options)])


def test_evaluate_with_a_scorer_that_knows_some_answers():
    questions = build_benchmark()[:8]

    def scorer(prompt: str, options: list[str]) -> list[float]:
        question = next(q for q in questions if q.prompt == prompt)
        knows = questions.index(question) < 6  # right on the first six, wrong on the last two
        best = question.answer if knows else (question.answer + 1) % len(options)
        return [np.log(0.7) if k == best else np.log(0.1) for k in range(len(options))]

    probs = evaluate(scorer, questions)
    assert probs.shape == (8, 4)
    assert np.allclose(probs.sum(axis=1), 1.0)
    assert np.allclose(probs.max(axis=1), 0.7)
    assert correct_answers(probs, questions).tolist() == [1, 1, 1, 1, 1, 1, 0, 0]


def test_bootstrap_interval():
    rng = np.random.default_rng(0)
    assert bootstrap_interval(np.ones(50), rng) == (1.0, 1.0)
    correct = np.array([1.0] * 80 + [0.0] * 20)  # 80% on 100 questions
    low, high = bootstrap_interval(correct, rng)
    # The textbook formula: 0.8 ± 1.96 * sqrt(0.8 * 0.2 / 100) = 0.8 ± 0.078
    assert low == pytest.approx(0.722, abs=0.02)
    assert high == pytest.approx(0.878, abs=0.02)
    # Four times the questions, half the width.
    wide = np.subtract(*bootstrap_interval(correct, rng)[::-1])
    narrow = np.subtract(*bootstrap_interval(np.tile(correct, 4), rng)[::-1])
    assert narrow == pytest.approx(wide / 2, rel=0.15)


def test_paired_bootstrap():
    rng = np.random.default_rng(0)
    a = np.array([1.0] * 70 + [0.0] * 30)
    same = paired_bootstrap(a, a, rng)
    assert same["difference"] == 0
    assert same["p_a_better"] == 0
    b = a.copy()
    b[:20] = 0  # b misses 20 questions that a gets right, and nothing else differs
    result = paired_bootstrap(a, b, rng)
    assert result["difference"] == pytest.approx(0.2)
    assert result["low"] > 0.1
    assert result["p_a_better"] == 1.0
    # Three points apart on different questions: could easily be luck.
    c = np.roll(a, 37)
    c[:3] = 0
    unsure = paired_bootstrap(a, c, rng)
    assert unsure["low"] < 0 < unsure["high"]


def test_calibration():
    confidence = np.array([0.9] * 10)
    half_right = np.array([1.0] * 5 + [0.0] * 5)
    assert expected_calibration_error(confidence, half_right) == pytest.approx(
        0.4
    )  # says 90%, is 50%
    nine_right = np.array([1.0] * 9 + [0.0])
    assert expected_calibration_error(confidence, nine_right) == pytest.approx(0.0)
    bins = reliability_bins(np.array([0.3, 0.5, 0.95, 1.0]), np.array([0.0, 1.0, 1.0, 1.0]))
    assert [b["count"] for b in bins] == [0, 1, 1, 0, 2]
    assert bins[0]["accuracy"] is None


def test_exact_match_and_judge():
    assert normalize("  The Paris! ") == "paris"
    assert exact_match("paris.", "Paris")
    assert not exact_match("It's Paris.", "Paris")
    assert contains_match("It's Paris.", "Paris")
    assert contains_match("Paris is large, but the capital is Marseille.", "Paris")  # fooled
    llm = ScriptedLLM(["CORRECT", "incorrect."])
    assert judge(llm, "Capital of France?", "Paris", "It's Paris.") is True
    assert judge(llm, "Capital of France?", "Paris", "Lyon") is False
    sent = llm.calls[0].messages[-1].content
    assert "Reference: Paris" in sent
    assert "Answer: It's Paris." in sent
    assert judge_agreement([True, False, True], [True, True, True]) == pytest.approx(2 / 3)


def test_export_structure_and_reproducibility(tmp_data_dir):
    def scorer(prompt: str, options: list[str]) -> list[float]:
        return [-float(len(prompt) % (k + 2)) for k in range(len(options))]

    def write() -> bytes:
        data = export.build({"gpt2": scorer, "qwen3-0.6b": lambda p, o: scorer(p, o)[::-1]})
        return export.write_json(export.LESSON, "results", data, seed=0, digits=4).read_bytes()

    assert write() == write()
    data = read_json(export.LESSON, "results")
    assert len(data["questions"]) == 200
    assert len(data["probs"]["gpt2"]) == 200
    assert [m["key"] for m in data["models"]] == ["gpt2", "qwen3-0.6b"]
    assert data["comparisons"][0]["a"] == "qwen3-0.6b"


def test_committed_export_shows_what_the_page_claims(monkeypatch):
    monkeypatch.delenv("AIO_DATA_DIR", raising=False)
    data = read_json(export.LESSON, "results")
    summary = data["summary"]
    # The two smallest models are two points apart, and that is not a real difference.
    close = next(c for c in data["comparisons"] if (c["a"], c["b"]) == ("smollm2-135m", "gpt2"))
    assert abs(close["difference"]) < 0.04
    assert close["low"] < 0 < close["high"]
    # The largest model is clearly better than the smallest overall, but not on every task.
    far = next(c for c in data["comparisons"] if (c["a"], c["b"]) == ("qwen3-0.6b", "gpt2"))
    assert far["low"] > 0.05
    tasks = {m: summary[m]["tasks"] for m in summary}
    assert tasks["qwen3-0.6b"]["agreement"]["accuracy"] < tasks["gpt2"]["agreement"]["accuracy"]
    # Stored probabilities reproduce the stored accuracy.
    answers = np.array([q["answer"] for q in data["questions"]])
    for model in summary:
        accuracy = (np.array(data["probs"][model]).argmax(axis=1) == answers).mean()
        assert accuracy == pytest.approx(summary[model]["accuracy"], abs=0.006)
