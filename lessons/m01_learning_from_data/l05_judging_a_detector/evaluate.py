"""The spam detector, judged: what one threshold does, and whether the choice survives new data.

uv run python -m lessons.m01_learning_from_data.l05_judging_a_detector.evaluate
"""

from __future__ import annotations

import numpy as np

from lessons.m01_learning_from_data.l05_judging_a_detector.judge import (
    Counts,
    at_rarity,
    break_even,
    cheapest_threshold,
    cost,
    count,
    for_new_rarity,
)
from lessons.m01_learning_from_data.l05_judging_a_detector.messages import (
    Part,
    WordDetector,
    load_messages,
    split,
)

PRICE_MISSED = 1
PRICE_LOST = 10  # a real message in the spam folder
SHARES = (0.12, 0.01, 0.001)
WAYS = ("promised", "paid", "rule", "calibrated")


def bill(p: np.ndarray, part: Part, threshold: float, share: float) -> float:
    """Cost per 1,000 messages."""
    counts = at_rarity(count(p, part.is_spam, threshold), share)
    return cost(counts, PRICE_MISSED, PRICE_LOST)


# region: calibrate
def calibrate(p_val: np.ndarray, is_spam: np.ndarray):
    """Learn on validation how far to stretch and shift the logit, so that p means what it says."""
    from sklearn.linear_model import LogisticRegression

    def logit(p: np.ndarray) -> np.ndarray:
        return np.log(p / (1 - p)).reshape(-1, 1)

    fit = LogisticRegression().fit(logit(p_val), is_spam)
    return lambda p: fit.predict_proba(logit(p))[:, 1]


# endregion


def try_split(messages: Part, seed: int) -> list[dict]:
    """Choose on validation, pay on test. Three ways to choose, at three rarities."""
    train, val, test = split(messages, seed)
    detector = WordDetector(train)
    p_val, p_test = detector(val.texts), detector(test.texts)
    repaired = calibrate(p_val, val.is_spam)(p_test)
    limit = break_even(PRICE_MISSED, PRICE_LOST)
    rows = []
    for share in SHARES:
        picked = cheapest_threshold(p_val, val.is_spam, share, PRICE_MISSED, PRICE_LOST)
        as_said = for_new_rarity(p_test, train.is_spam.mean(), share)
        honest = for_new_rarity(repaired, val.is_spam.mean(), share)
        rows.append(
            {
                "share": share,
                "promised": bill(p_val, val, picked, share),
                "paid": bill(p_test, test, picked, share),
                "rule": bill(as_said, test, limit, share),
                "calibrated": bill(honest, test, limit, share),
                "nothing": 1000 * share * PRICE_MISSED,
            }
        )
    return rows


def many_splits(messages: Part, n: int = 20) -> list[dict]:
    """The same choice on ``n`` reshuffles: averages, and how often it beats doing nothing."""
    runs = [try_split(messages, seed) for seed in range(n)]
    table = []
    for i, share in enumerate(SHARES):
        column = {key: np.array([run[i][key] for run in runs]) for key in runs[0][i]}
        table.append(
            {
                "share": share,
                "splits": n,
                "nothing": float(column["nothing"][0]),
                "paid_worst": float(column["paid"].max()),
                "rule_worst": float(column["rule"].max()),
                **{key: float(np.mean(column[key])) for key in WAYS},
                "paid_beats_nothing": int((column["paid"] < column["nothing"]).sum()),
                "rule_beats_nothing": int((column["rule"] < column["nothing"]).sum()),
                "calibrated_beats_nothing": int((column["calibrated"] < column["nothing"]).sum()),
            }
        )
    return table


def honesty(messages: Part, low: float = 0.7, high: float = 0.8, n: int = 20) -> dict:
    """Of the new messages with p between ``low`` and ``high``, how many are spam?"""
    said, spam = [], []
    for seed in range(n):
        train, _, test = split(messages, seed)
        p = WordDetector(train)(test.texts)
        inside = (p > low) & (p < high)
        said.extend(p[inside])
        spam.extend(test.is_spam[inside])
    return {
        "low": low,
        "high": high,
        "messages": len(said),
        "said": float(np.mean(said)),
        "spam": float(np.mean(spam)),
    }


def main() -> None:
    messages = load_messages()
    train, _, test = split(messages)
    p = WordDetector(train)(test.texts)
    counts: Counts = count(p, test.is_spam, 0.5)
    print(f"test, threshold 50%: {counts}")
    print(f"accuracy {counts.accuracy:.1%}, recall {counts.recall:.1%}", end="")
    print(f", precision {counts.precision:.1%}, doing nothing {1 - test.is_spam.mean():.1%}")
    for share in SHARES:
        rare = at_rarity(counts, share)
        print(f"  spam {share:.1%}: precision {rare.precision:.1%}, accuracy {rare.accuracy:.1%}")
    prices = f"missed {PRICE_MISSED}, lost message {PRICE_LOST}"
    print(f"\ncost per 1,000 messages, average of 20 splits ({prices})")
    print("spam    promised   paid   rule   calibrated   nothing   beats nothing")
    for row in many_splits(messages):
        print(
            f"{row['share']:5.1%}   {row['promised']:8.1f} {row['paid']:6.1f} {row['rule']:6.1f}"
            f"   {row['calibrated']:10.1f}   {row['nothing']:7.1f}"
            f"   {row['paid_beats_nothing']}, {row['rule_beats_nothing']},"
            f" {row['calibrated_beats_nothing']} of {row['splits']}"
        )
    band = honesty(messages)
    print(f"\nof {band['messages']} messages with p from 70% to 80%, {band['spam']:.0%} are spam")


if __name__ == "__main__":
    main()
