"""Write what the page shows: the detector's scores, and how the choices did on 20 reshuffles.

    uv run python -m lessons.m01_learning_from_data.l05_judging_a_detector.export

Files written to web/public/data/m01_learning_from_data/l05_judging_a_detector/:

* scores.json: p(spam) as a logit and the number of digits of every validation and test message,
  spam and real ones apart, and a few results in Python for the web tests. No message texts.
* choices.json: the output of ``evaluate.py``.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m01_learning_from_data.l05_judging_a_detector.evaluate import honesty, many_splits
from lessons.m01_learning_from_data.l05_judging_a_detector.judge import at_rarity, cost, count
from lessons.m01_learning_from_data.l05_judging_a_detector.messages import (
    SEED,
    Part,
    WordDetector,
    count_digits,
    load_messages,
    split,
)

LESSON = "m01_learning_from_data/l05_judging_a_detector"


def groups(values: np.ndarray, part: Part) -> dict[str, np.ndarray]:
    return {
        "spam": np.sort(values[part.is_spam == 1]),
        "real": np.sort(values[part.is_spam == 0]),
    }


def main() -> None:
    seed_everything(SEED)
    messages = load_messages()
    train, val, test = split(messages)
    detector = WordDetector(train)

    def logits(part: Part) -> np.ndarray:
        p = detector(part.texts)
        return np.round(np.log(p / (1 - p)), 3)

    reference = []
    for z in (-2.0, 0.0, 1.0):
        for share in (0.12, 0.01, 0.001):
            counts = at_rarity(count(logits(test), test.is_spam, z), share)
            reference.append(
                {
                    "z": z,
                    "share": share,
                    "recall": counts.recall,
                    "precision": counts.precision,
                    "accuracy": counts.accuracy,
                    "cost": cost(counts, 1, 10),
                }
            )
    write_json(
        LESSON,
        "scores",
        {
            "train_share": float(train.is_spam.mean()),
            "words": {"val": groups(logits(val), val), "test": groups(logits(test), test)},
            "digits": {
                "val": groups(count_digits(val.texts), val),
                "test": groups(count_digits(test.texts), test),
            },
            "reference": reference,
        },
        seed=SEED,
        digits=6,
    )
    write_json(
        LESSON,
        "choices",
        {"rows": many_splits(messages), "honesty": honesty(messages)},
        seed=SEED,
        digits=4,
    )
    print(f"Wrote scores and choices for {LESSON}")


if __name__ == "__main__":
    main()
