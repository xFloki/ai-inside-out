"""Tests for m07_rag/l07_evaluating_rag. Fast and offline: see lessons/AGENTS.md.

No model is loaded: vectors come from the bag-of-words ``toy_embed`` and replies from
``ScriptedLLM`` or from the recording of the real model.
"""

from __future__ import annotations

import json

import pytest

from lessons.common.data import repo_root
from lessons.common.export import read_json
from lessons.common.llm import ScriptedLLM
from lessons.m07_rag.l07_evaluating_rag import export
from lessons.m07_rag.l07_evaluating_rag.corpus import (
    Chunk,
    Question,
    build_chunks,
    is_relevant,
    load_documents,
    load_questions,
)
from lessons.m07_rag.l07_evaluating_rag.embedder import toy_embed
from lessons.m07_rag.l07_evaluating_rag.evaluating_rag import (
    ANSWER_KEYS,
    K_MAX,
    Record,
    check_judge,
    diagnose,
    evaluate_one,
    judge_agreement,
    summarize,
)
from lessons.m07_rag.l07_evaluating_rag.judge import faithfulness, judged_correct
from lessons.m07_rag.l07_evaluating_rag.metrics import (
    ABSTAIN,
    abstained,
    first_relevant_rank,
    groundedness,
    matches_keys,
    mean,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    split_claims,
)
from lessons.m07_rag.l07_evaluating_rag.rag import Retriever, System
from lessons.m07_rag.l07_evaluating_rag.recorded import RecordedLLM

EXPORTED = repo_root() / "web" / "public" / "data" / export.LESSON / "eval.json"

CHUNKS = [
    Chunk(0, "meals", "Dinner is at 19:00 in the Main House."),
    Chunk(1, "ferry", "The ferry sails on Tuesdays and Fridays."),
    Chunk(2, "meals", "Breakfast is laid out from 07:00."),
]
DINNER = Question(
    "t1", "plain", "At what time is dinner?", "At 19:00.", "meals", "Dinner is at 19:00"
)
NO_ANSWER = Question("t2", "unanswerable", "What is the wifi password?", None, None, None)


def test_retrieval_metrics_on_a_hand_checked_ranking():
    relevant = [False, False, True, False]  # the evidence is the third result
    assert first_relevant_rank(relevant) == 3
    assert recall_at_k(relevant, 2) == 0.0
    assert recall_at_k(relevant, 3) == 1.0
    assert precision_at_k(relevant, 3) == pytest.approx(1 / 3)
    assert reciprocal_rank(relevant) == pytest.approx(1 / 3)
    assert reciprocal_rank([False, False]) == 0.0
    # two relevant chunks, one of them in the top 3: half of what there is to find
    assert recall_at_k([True, False, False, True], 3, n_relevant=2) == 0.5


def test_mrr_of_five_questions_by_hand():
    ranks = [1, 3, None, 2, 1]
    rr = [reciprocal_rank([rank == p for p in range(1, 6)]) for rank in ranks]
    assert mean(rr) == pytest.approx((1 + 1 / 3 + 0 + 1 / 2 + 1) / 5)


def test_groundedness_counts_copied_words_and_is_blind_to_negation():
    context = "Dinner is at 19:00 in the Main House. The ferry does sail on Fridays."
    assert groundedness("Dinner is at 19:00.", context) == 1.0
    assert groundedness("Dinner is at 18:00.", context) == 0.5  # "dinner" yes, "18:00" no
    assert groundedness("The ferry does not sail on Fridays.", context) == 1.0  # the blind spot


def test_rule_based_correctness():
    assert matches_keys("Only on Wednesdays and Sundays.", [["wednesdays"], ["sundays"]])
    assert not matches_keys("Only on Wednesdays.", [["wednesdays"], ["sundays"]])
    assert matches_keys("Dinner is served at 7 pm.", [["19:00", "7 pm"]])
    assert not matches_keys("It was founded in 2016.", [["16"]])  # 16 is not inside 2016
    assert not matches_keys("Within 300 metres.", [["30"]])
    assert abstained(ABSTAIN)
    assert not abstained("At 19:00.")


def test_every_answerable_question_has_keys_that_its_reference_answer_passes():
    for q in load_questions():
        if q.answer is None:
            assert q.id not in ANSWER_KEYS
        else:
            assert matches_keys(q.answer, ANSWER_KEYS[q.id]), q.id


def test_faithfulness_is_the_share_of_supported_sentences():
    answer = "Dinner is at 19:00. It is served on the pier."
    assert split_claims(answer) == ["Dinner is at 19:00.", "It is served on the pier."]
    judge = ScriptedLLM(["YES", "NO"])
    score, verdicts = faithfulness(answer, CHUNKS[:1], judge)
    assert score == 0.5
    assert [v["supported"] for v in verdicts] == [True, False]
    assert "[1] Dinner is at 19:00 in the Main House." in judge.calls[0].messages[-1].content
    assert "Statement: Dinner is at 19:00." in judge.calls[0].messages[-1].content


def test_abstaining_is_faithful_and_no_context_supports_nothing():
    never_called = ScriptedLLM([])
    assert faithfulness(ABSTAIN, CHUNKS[:1], never_called) == (1.0, [])
    score, verdicts = faithfulness("Dinner is at noon.", [], never_called)
    assert score == 0.0
    assert verdicts == [{"claim": "Dinner is at noon.", "supported": False}]
    assert never_called.calls == []


def test_the_correctness_judge_sees_the_reference_and_the_answer():
    judge = ScriptedLLM(["YES"])
    assert judged_correct("At what time is dinner?", "At 19:00.", "Seven in the evening.", judge)
    prompt = judge.calls[0].messages[-1].content
    assert "Reference answer: At 19:00." in prompt
    assert "Student answer: Seven in the evening." in prompt


def test_evaluate_one_scores_retrieval_and_generation_separately():
    retriever = Retriever(CHUNKS, toy_embed)
    ANSWER_KEYS["t1"] = [["19:00"]]
    try:
        # the model is shown the right chunk and still answers wrongly
        llm = ScriptedLLM(["Dinner is at 18:00.", "NO", "NO"])
        record = evaluate_one(DINNER, System("s", "lexical", 1), retriever, CHUNKS, llm)
    finally:
        del ANSWER_KEYS["t1"]
    assert record.ranking[0] == 0
    assert record.rank == 1  # retrieval did its job
    assert record.correct is False
    assert record.judged_correct is False
    assert record.faithfulness == 0.0  # the fault is in the answer
    assert is_relevant(CHUNKS[0], DINNER)


def test_an_unanswerable_question_is_correct_only_when_the_model_abstains():
    retriever = Retriever(CHUNKS, toy_embed)
    system = System("s", "lexical", 1)
    good = evaluate_one(NO_ANSWER, system, retriever, CHUNKS, ScriptedLLM([ABSTAIN]))
    assert good.correct
    assert good.judged_correct
    assert good.faithfulness == 1.0
    assert good.rank is None
    bad = evaluate_one(NO_ANSWER, system, retriever, CHUNKS, ScriptedLLM(["It is reef123.", "NO"]))
    assert not bad.correct
    assert bad.faithfulness == 0.0


def test_summarize_and_judge_agreement():
    def record(qid: str, rank: int | None, correct: bool, judged: bool) -> Record:
        return Record(qid, [], rank, "an answer", False, correct, judged, 1.0, 1.0, [])

    questions = [DINNER, Question("t3", "plain", "?", "x", "d", "e"), NO_ANSWER]
    records = [record("t1", 1, True, True), record("t3", 4, False, True)]
    records.append(Record("t2", [], None, ABSTAIN, True, True, True, 1.0, 1.0, []))
    summary = summarize(records, questions, k=3)
    assert summary["recall_at_k"] == 0.5  # rank 1 is inside the top 3, rank 4 is not
    assert summary["mrr"] == pytest.approx((1 + 1 / 4) / 2)
    assert summary["correct"] == 0.5
    # t3 is wrong and its evidence sat at rank 4, outside the top 3: retrieval lost it
    assert [diagnose(r, 3) for r in records[:2]] == ["correct", "retrieval"]
    assert diagnose(records[1], 5) == "generation"  # with k = 5 the evidence was in the prompt
    assert summary["lost_in_retrieval"] == 0.5
    assert summary["lost_in_generation"] == 0.0
    assert summary["abstained_unanswerable"] == 1.0
    agreement = judge_agreement({"s": records}, questions)
    assert agreement == {"n": 2, "agree": 1, "judge_only": 1, "rules_only": 0}


def test_the_test_set_is_usable_with_these_chunks():
    chunks = build_chunks(load_documents())
    questions = load_questions()
    assert len(questions) == 48
    for q in questions:
        if q.answer is not None:
            assert sum(is_relevant(c, q) for c in chunks) == 1, q.id


def test_exported_summary_matches_the_exported_records():
    """Recompute the page's headline numbers from the page's own per-question records."""
    data = json.loads(EXPORTED.read_text(encoding="utf-8"))["data"]
    questions = {q["id"]: q for q in data["questions"]}
    for system in data["systems"]:
        records = data["records"][system["id"]]
        assert len(records) == 48
        answerable = [r for r in records if questions[r["question"]]["answer"] is not None]
        for r in answerable:
            q = questions[r["question"]]
            hits = [
                data["chunks"][i]["doc"] == q["doc"] and q["evidence"] in data["chunks"][i]["text"]
                for i in r["ranking"]
            ]
            assert r["rank"] == first_relevant_rank(hits)
        k = system["k"]
        recall = mean([float(r["rank"] is not None and r["rank"] <= k) for r in answerable])
        correct = mean([float(r["correct"]) for r in answerable])
        faithful = mean([r["faithfulness"] for r in records])
        summary = data["summary"][system["id"]]
        assert summary["recall_at_k"] == pytest.approx(recall, abs=1e-3)
        assert summary["correct"] == pytest.approx(correct, abs=1e-3)
        assert summary["faithfulness"] == pytest.approx(faithful, abs=1e-3)
    assert len(data["curves"]["dense"]["recall"]) == K_MAX


def test_export_is_reproducible(tmp_data_dir):
    """The whole export, with word-count vectors and recorded replies, twice."""

    def run_export():
        fallback = ScriptedLLM(default=ABSTAIN)  # for prompts the real run never saw
        llm = RecordedLLM(live=fallback, save=False)
        export.main(embedders={"dense": toy_embed, "lexical": toy_embed}, llm=llm)
        return (tmp_data_dir / export.LESSON / "eval.json").read_bytes()

    assert run_export() == run_export()
    data = read_json(export.LESSON, "eval")
    assert [s["id"] for s in data["systems"]] == [
        "closed_book",
        "lexical_k3",
        "dense_k1",
        "dense_k3",
        "dense_k5",
    ]


def test_from_scratch_metrics_agree_with_scikit_learn():
    import numpy as np

    from lessons.common.seeds import make_rng
    from lessons.m07_rag.l07_evaluating_rag.with_libraries import (
        from_scratch,
        mrr_with_sklearn,
        recall_at_k_with_sklearn,
    )

    rng = make_rng(0)
    scores = rng.normal(size=(40, 30))
    relevant = rng.integers(0, 30, size=40)
    scores[np.arange(40), relevant] += 1.0
    mrr, recall = from_scratch(scores, relevant, k=3)
    assert mrr == pytest.approx(mrr_with_sklearn(scores, relevant))
    assert recall == pytest.approx(recall_at_k_with_sklearn(scores, relevant, 3))


def test_check_judge_counts_the_inventions_the_judge_accepts():
    def record(question: str, answer: str, rank: int | None, correct: bool = False) -> Record:
        return Record(question, [0, 1, 2], rank, answer, False, correct, False, 1.0, 1.0, [])

    invented = [
        record("a", "Dinner is at 6 PM.", None),
        record("b", "The ferry sails daily.", None),
        record("c", "Breakfast is at 07:00.", None, correct=True),  # a lucky guess: not planted
        record("d", "There is no lunch.", None),  # its evidence is not in the prompt: skipped
    ]
    retrieved = [record("a", "", 1), record("b", "", 2), record("c", "", 3), record("d", "", None)]
    judge = ScriptedLLM(["YES", "NO"])
    planted = check_judge(invented, retrieved, 3, CHUNKS, judge)
    assert [(p["question"], p["caught"]) for p in planted] == [("a", False), ("b", True)]


def test_readme_table_matches_the_exported_numbers():
    data = json.loads(EXPORTED.read_text(encoding="utf-8"))["data"]
    readme = (repo_root() / "lessons" / export.LESSON / "README.md").read_text(encoding="utf-8")
    columns = ["recall_at_k", "mrr", "faithfulness", "groundedness", "correct", "judged_correct"]
    for system, summary in data["summary"].items():
        row = f"{system:<13}" + "".join(f"{summary[name]:>16.2f}" for name in columns)
        assert row in readme, f"README row for {system} is out of date: expected {row!r}"
    caught = sum(p["caught"] for p in data["judge_check"])
    assert f"catches {caught} of {len(data['judge_check'])} planted wrong answers" in readme
