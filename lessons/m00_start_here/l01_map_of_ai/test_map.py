"""Tests for the map data and the three tiny programs."""

from __future__ import annotations

import json
from itertools import pairwise

import numpy as np

from lessons.common.data import repo_root
from lessons.common.export import read_json
from lessons.m00_start_here.l01_map_of_ai import export
from lessons.m00_start_here.l01_map_of_ai.field import (
    LANDMARKS,
    MILESTONES,
    RINGS,
    WINTERS,
    ring_path,
)
from lessons.m00_start_here.l01_map_of_ai.three_programs import (
    TEST,
    TRAIN,
    accuracy,
    generate,
    learn_next_words,
    learn_word_scores,
    learned,
    rule_based,
)

# ----------------------------------------------------------------------------- map


def curriculum() -> tuple[set[str], set[str]]:
    data = json.loads((repo_root() / "curriculum.json").read_text(encoding="utf-8"))
    modules = {module["id"] for module in data["modules"]}
    lessons = {lesson["id"] for module in data["modules"] for lesson in module["lessons"]}
    return modules, lessons


def test_rings_nest_one_inside_the_other():
    assert [ring.id for ring in RINGS] == ["ai", "ml", "dl", "genai"]
    assert ring_path("ai") == ["ai"]
    assert ring_path("genai") == ["ai", "ml", "dl", "genai"]
    for outer, inner in pairwise(RINGS):
        assert inner.parent == outer.id


def test_every_ring_has_landmarks_and_every_landmark_has_a_ring():
    ring_ids = {ring.id for ring in RINGS}
    assert {landmark.ring for landmark in LANDMARKS} == ring_ids
    assert len({landmark.id for landmark in LANDMARKS}) == len(LANDMARKS)


def test_links_point_at_real_modules_and_lessons():
    modules, lessons = curriculum()
    for ring in RINGS:
        assert set(ring.modules) <= modules
    for landmark in LANDMARKS:
        assert landmark.lesson is None or landmark.lesson in lessons
    for milestone in MILESTONES:
        assert set(milestone.lessons) <= lessons


def test_timeline_is_in_order_and_complete():
    years = [milestone.year for milestone in MILESTONES]
    assert years == sorted(years)
    assert years[0] < 1960
    assert years[-1] >= 2024
    ring_ids = {ring.id for ring in RINGS}
    for milestone in MILESTONES:
        assert milestone.ring in ring_ids
        assert milestone.what.endswith(".")
        assert milestone.why.endswith(".")
        assert milestone.source  # every entry can be checked
    assert 6 <= sum(milestone.major for milestone in MILESTONES) <= 10


def test_each_ring_first_appears_later_than_the_one_around_it():
    first_year = {}
    for milestone in MILESTONES:
        first_year.setdefault(milestone.ring, milestone.year)
    assert first_year["ai"] < first_year["ml"] < first_year["dl"] < first_year["genai"]


def test_winters_do_not_overlap():
    first, second = WINTERS
    assert first["start"] < first["end"] < second["start"] < second["end"]


# ------------------------------------------------------------------ three programs


def test_the_hand_written_rule_is_fooled_by_new_messages():
    assert rule_based("win a free prize now") == "spam"
    assert rule_based("free lunch at the meeting") == "spam"  # wrong: it is ham
    assert rule_based("click to claim your money") == "ham"  # wrong: it is spam
    assert accuracy(rule_based, TEST) == 0.5


def test_the_learner_finds_its_own_rule():
    word_scores = learn_word_scores(TRAIN)
    assert word_scores["prize"] > 0 > word_scores["meeting"]
    # "free" appears three times in spam and once in ham: weak evidence, not a verdict.
    assert 0 < word_scores["free"] < word_scores["prize"]
    assert learned("free lunch at the meeting", word_scores) == "ham"
    assert learned("click to claim your money", word_scores) == "spam"
    assert accuracy(lambda message: learned(message, word_scores), TEST) == 1.0
    assert learned("", word_scores) == "ham"  # no evidence, no alarm


def test_word_score_by_hand():
    # Two messages, vocabulary {a, b}. Spam has a once; ham has b once.
    scores = learn_word_scores([("a", "spam"), ("b", "ham")])
    # score(a) = log((1 + 1) / (1 + 2)) - log((0 + 1) / (1 + 2)) = log 2
    assert np.isclose(scores["a"], np.log(2))
    assert np.isclose(scores["b"], -np.log(2))


def test_the_generator_only_uses_word_pairs_it_has_seen():
    spam = [message for message, label in TRAIN if label == "spam"]
    next_words = learn_next_words(spam)
    seen_pairs = set()
    for message in spam:
        words = ["<start>", *message.split(), "<end>"]
        seen_pairs.update(pairwise(words))
    rng = np.random.default_rng(0)
    for _ in range(20):
        words = ["<start>", *generate(next_words, rng).split()]
        assert 2 <= len(words) <= 13
        assert set(pairwise(words)) <= seen_pairs


def test_the_generator_is_reproducible_and_can_say_something_new():
    spam = [message for message, label in TRAIN if label == "spam"]
    next_words = learn_next_words(spam)
    first = [generate(next_words, np.random.default_rng(0)) for _ in range(1)]
    again = [generate(next_words, np.random.default_rng(0)) for _ in range(1)]
    assert first == again
    rng = np.random.default_rng(0)
    generated = {generate(next_words, rng) for _ in range(30)}
    assert generated - set(spam)  # at least one message that is not a copy of the training data


# -------------------------------------------------------------------------- export


def test_export_writes_reproducible_files(tmp_data_dir):
    export.main()
    first = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    export.main()
    second = {f.name: f.read_bytes() for f in sorted((tmp_data_dir / export.LESSON).iterdir())}
    assert first == second
    assert set(first) == {"field.json", "three_programs.json"}

    field = read_json(export.LESSON, "field")
    assert len(field["rings"]) == 4
    assert len(field["milestones"]) == len(MILESTONES)
    programs = read_json(export.LESSON, "three_programs")
    assert programs["rule_accuracy"] == 0.5
    assert programs["learned_accuracy"] == 1.0
    assert len(programs["generated"]) == export.N_GENERATED


def test_learned_scores_are_naive_bayes():
    """The from-scratch word scores equal scikit-learn's naive Bayes log-probability gaps."""
    from lessons.m00_start_here.l01_map_of_ai.with_sklearn import fit_with_sklearn

    model = fit_with_sklearn(TRAIN)
    vectorizer, naive_bayes = model.steps[0][1], model.steps[1][1]
    classes = list(naive_bayes.classes_)
    gap = (
        naive_bayes.feature_log_prob_[classes.index("spam")]
        - naive_bayes.feature_log_prob_[classes.index("ham")]
    )
    word_scores = learn_word_scores(TRAIN)
    for word, column in vectorizer.vocabulary_.items():
        assert np.isclose(word_scores[word], gap[column])
    for message, _ in TEST:
        assert model.predict([message])[0] == learned(message, word_scores)
