"""Write what the page shows: every question with its answers and scores, and the summary.

    uv run python -m lessons.m07_rag.l09_knowing_when_not_to_answer.export

Files written to web/public/data/m07_rag/l09_knowing_when_not_to_answer/:

* items.json: the 120 questions, what the model said, whether it is right, and three scores.
* results.json: both ways of asking, the three scores compared, and numbers for the web tests.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l09_knowing_when_not_to_answer.answer_or_pass import (
    answer_above,
    ranking_quality,
    tally,
)
from lessons.m07_rag.l09_knowing_when_not_to_answer.evaluate import (
    SCORES,
    WAYS,
    arrays,
    bill,
    halves,
    load_items,
)

LESSON = "m07_rag/l09_knowing_when_not_to_answer"
SEED = 0


def main() -> None:
    seed_everything(SEED)
    items = load_items()
    rows = [
        {
            "id": item.question.id,
            "question": item.question.question,
            "answer": item.question.answer,
            "found": item.found,
            "said": item.text["must_answer"],
            "verdict": item.verdict["must_answer"],
            "score": item.score,
        }
        for item in items
    ]
    write_json(LESSON, "items", {"items": rows}, seed=SEED, digits=8)

    reference = []
    for name in SCORES:
        score, is_right = arrays(items, name)
        for n in (20, 50, 80):
            threshold = np.sort(score)[::-1][n]
            o = answer_above(threshold, score, is_right)
            reference.append({"score": name, "n": o.right + o.wrong, "wrong": o.wrong})
    ways = {way: tally([item.verdict[way] for item in items]) for way in WAYS}
    write_json(
        LESSON,
        "results",
        {
            "ways": {
                way: {
                    "right": o.right,
                    "wrong": o.wrong,
                    "passed": o.passed,
                    "coverage": o.coverage,
                    "error_rate": o.error_rate,
                    "bill": bill(o),
                }
                for way, o in ways.items()
            },
            "scores": {
                name: {"ranking": ranking_quality(*arrays(items, name)), **halves(items, name)}
                for name in SCORES
            },
            "reference": reference,
        },
        seed=SEED,
        digits=5,
    )
    print(f"Wrote items and results for {LESSON}")


if __name__ == "__main__":
    main()
