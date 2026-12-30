"""One model, 120 questions, and four ways to decide when it stays silent.

    uv run python -m lessons.m07_rag.l09_knowing_when_not_to_answer.evaluate

The answers are recorded (``record.py``) and were marked by reading them (``verdicts.json``).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from lessons.common.seeds import make_rng
from lessons.m07_rag.l09_knowing_when_not_to_answer.answer_or_pass import (
    Outcome,
    answer_above,
    ranking_quality,
    tally,
)
from lessons.m07_rag.l09_knowing_when_not_to_answer.corpus import Question, load_questions
from lessons.m07_rag.l09_knowing_when_not_to_answer.rag import DECLINE

HERE = Path(__file__).parent
WAYS = ("must_answer", "may_decline")
SCORES = ("similarity", "token", "check")
PRICE_WRONG, PRICE_PASSED = 10, 1


@dataclass(frozen=True)
class Item:
    """One question, both answers, and everything measured about them."""

    question: Question
    found: bool  # the sentence with the answer is in the three excerpts
    text: dict[str, str]  # the reply, by way of asking
    verdict: dict[str, str]  # "right", "wrong" or "declined"
    score: dict[str, float]  # of the "must answer" reply


def load_items() -> list[Item]:
    recorded = json.loads((HERE / "recorded" / "answers.json").read_text("utf-8"))["answers"]
    verdicts = json.loads((HERE / "verdicts.json").read_text("utf-8"))

    def verdict(way: str, q: str) -> str:
        if q in verdicts[way]["declined"] or recorded[q][way]["text"] == DECLINE:
            return "declined"
        return "wrong" if q in verdicts[way]["wrong"] else "right"

    items = []
    for q in load_questions():
        r = recorded[q.id]
        items.append(
            Item(
                q,
                r["found"],
                {way: r[way]["text"] for way in WAYS},
                {way: verdict(way, q.id) for way in WAYS},
                {
                    "similarity": r["similarity"],
                    "token": r["must_answer"]["token_logprob"],
                    "check": r["must_answer"]["check"],
                },
            )
        )
    return items


def arrays(items: list[Item], name: str) -> tuple[np.ndarray, np.ndarray]:
    """The score of every answer, minus infinity where the model declined, and who is right."""
    verdicts = [item.verdict["must_answer"] for item in items]
    score = [
        -np.inf if v == "declined" else item.score[name]
        for item, v in zip(items, verdicts, strict=True)
    ]
    return np.array(score), np.array(verdicts) == "right"


# region: choose
def bill(outcome: Outcome) -> float:
    """Per 100 questions, so that passing every question on costs 100."""
    n = outcome.right + outcome.wrong + outcome.passed
    return 100 * outcome.bill(PRICE_WRONG, PRICE_PASSED) / n


def cheapest(score: np.ndarray, is_right: np.ndarray) -> float:
    """The threshold with the lowest bill. Infinity shows nothing."""
    stops = [np.inf, *np.unique([-np.inf, *score])]
    return min(
        stops,
        key=lambda t: bill(answer_above(t, score, is_right)),
    )


# endregion


def halves(items: list[Item], name: str, n: int = 1000) -> dict[str, float]:
    """Choose the cheapest threshold on 60 random questions and pay on the other 60."""
    score, is_right = arrays(items, name)
    rng = make_rng(0)
    promised, paid = [], []
    for _ in range(n):
        order = rng.permutation(len(items))
        choose, new = np.split(order, 2)
        threshold = cheapest(score[choose], is_right[choose])
        promised.append(bill(answer_above(threshold, score[choose], is_right[choose])))
        paid.append(bill(answer_above(threshold, score[new], is_right[new])))
    return {
        "promised": float(np.mean(promised)),
        "paid": float(np.mean(paid)),
        "beats_passing_all": float(np.mean(np.array(paid) < 100)),
    }


def main() -> None:
    items = load_items()
    print("                right  wrong  passed  coverage  error rate  bill per 100")
    for way in WAYS:
        o = tally([item.verdict[way] for item in items])
        print(
            f"{way:14s}  {o.right:5d}  {o.wrong:5d}  {o.passed:6d}  {o.coverage:8.0%}"
            f"  {o.error_rate:10.1%}  {bill(o):12.0f}"
        )
    evidence = [item for item in items if item.found]
    right = sum(item.verdict["must_answer"] == "right" for item in evidence)
    print(f"\nwith the evidence in the excerpts, {right} of {len(evidence)} answers are right\n")
    print("score        ranks right above wrong   bill promised   bill paid   beats passing all")
    for name in SCORES:
        row = halves(items, name)
        print(
            f"{name:11s}  {ranking_quality(*arrays(items, name)):23.2f}"
            f"   {row['promised']:13.0f}   {row['paid']:9.0f}   {row['beats_passing_all']:17.0%}"
        )


if __name__ == "__main__":
    main()
