"""Write the data the map page shows.

    uv run python -m lessons.m00_start_here.l01_map_of_ai.export

Files written to web/public/data/m00_start_here/l01_map_of_ai/:

* field.json: the nested rings, their landmarks, the timeline and the two AI winters.
* three_programs.json: what the rule, the learner and the generator of `three_programs.py`
  do on the toy messages (the messages themselves are illustrative).
"""

from __future__ import annotations

from dataclasses import asdict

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


def build_field() -> dict:
    return {
        "rings": [asdict(ring) for ring in RINGS],
        "landmarks": [asdict(landmark) for landmark in LANDMARKS],
        "milestones": [asdict(milestone) for milestone in MILESTONES],
        "winters": list(WINTERS),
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
