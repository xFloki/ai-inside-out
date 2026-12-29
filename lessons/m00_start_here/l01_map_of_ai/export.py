"""Write the data the map page shows.

    uv run python -m lessons.m00_start_here.l01_map_of_ai.export

Files written to web/public/data/m00_start_here/l01_map_of_ai/:

* field.json: the nested rings, their landmarks, the timeline and the two AI winters, plus the
  titles of the course modules and lessons they link to (read from curriculum.json).
* three_programs.json: what the rule, the learner and the generator of `three_programs.py`
  do on the toy messages (the messages themselves are illustrative).
"""

from __future__ import annotations

import json
from dataclasses import asdict

from lessons.common.data import repo_root
from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m00_start_here.l01_map_of_ai.field import LANDMARKS, MILESTONES, RINGS, WINTERS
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

LESSON = "m00_start_here/l01_map_of_ai"
SEED = 0
N_GENERATED = 6


def course_titles() -> tuple[dict[str, str], dict[str, str]]:
    """Titles of the modules and lessons the map links to, from the course manifest."""
    course = json.loads((repo_root() / "curriculum.json").read_text(encoding="utf-8"))
    linked_modules = {module for ring in RINGS for module in ring.modules}
    linked_lessons = {landmark.lesson for landmark in LANDMARKS if landmark.lesson}
    linked_lessons |= {lesson for milestone in MILESTONES for lesson in milestone.lessons}
    linked_modules |= {lesson.split("/")[0] for lesson in linked_lessons}
    modules = {m["id"]: m["title"] for m in course["modules"] if m["id"] in linked_modules}
    lessons = {
        lesson["id"]: lesson["title"]
        for m in course["modules"]
        for lesson in m["lessons"]
        if lesson["id"] in linked_lessons
    }
    return modules, lessons


def build_field() -> dict:
    module_titles, lesson_titles = course_titles()
    return {
        "rings": [asdict(ring) for ring in RINGS],
        "landmarks": [asdict(landmark) for landmark in LANDMARKS],
        "milestones": [asdict(milestone) for milestone in MILESTONES],
        "winters": list(WINTERS),
        "module_titles": module_titles,
        "lesson_titles": lesson_titles,
    }


def build_three_programs() -> dict:
    rng = seed_everything(SEED)
    word_scores = learn_word_scores(TRAIN)
    next_words = learn_next_words([message for message, label in TRAIN if label == "spam"])
    return {
        "train": [{"message": message, "label": label} for message, label in TRAIN],
        "test": [
            {
                "message": message,
                "label": label,
                "rule": rule_based(message),
                "learned": learned(message, word_scores),
                "score": sum(word_scores.get(word, 0.0) for word in message.split()),
            }
            for message, label in TEST
        ],
        "word_scores": word_scores,
        "rule_accuracy": accuracy(rule_based, TEST),
        "learned_accuracy": accuracy(lambda message: learned(message, word_scores), TEST),
        "generated": [generate(next_words, rng) for _ in range(N_GENERATED)],
    }


def main() -> None:
    write_json(LESSON, "field", build_field())
    write_json(LESSON, "three_programs", build_three_programs(), seed=SEED, digits=4)
    print(f"Wrote field.json and three_programs.json for {LESSON}")


if __name__ == "__main__":
    main()
