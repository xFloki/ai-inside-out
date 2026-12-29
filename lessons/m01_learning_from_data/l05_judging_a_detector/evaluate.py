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


def bill(p: np.ndarray, part: Part, threshold: float, share: float) -> float:
    """Cost per 1,000 messages."""
    counts = at_rarity(count(p, part.is_spam, threshold), share)
    return cost(counts, PRICE_MISSED, PRICE_LOST)


def try_split(messages: Part, seed: int) -> list[dict]:
    """Choose on validation, pay on test. Two ways to choose, at three rarities."""
    train, val, test = split(messages, seed)
    detector = WordDetector(train)
    p_val, p_test = detector(val.texts), detector(test.texts)
    rows = []
    for share in SHARES:
        picked = cheapest_threshold(p_val, val.is_spam, share, PRICE_MISSED, PRICE_LOST)
        honest = for_new_rarity(p_test, train.is_spam.mean(), share)
        rows.append(
            {
                "share": share,
                "promised": bill(p_val, val, picked, share),
                "paid": bill(p_test, test, picked, share),
                "rule": bill(honest, test, break_even(PRICE_MISSED, PRICE_LOST), share),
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
                **{key: float(np.mean(column[key])) for key in ("promised", "paid", "rule")},
                "paid_beats_nothing": int((column["paid"] < column["nothing"]).sum()),
                "rule_beats_nothing": int((column["rule"] < column["nothing"]).sum()),
            }
        )
    return table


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
    print("\ncost per 1,000 messages, average of 20 splits (missed 1, lost message 10)")
    print("spam    promised   paid   rule   nothing   beats nothing (paid, rule)")
    for row in many_splits(messages):
        print(
            f"{row['share']:5.1%}   {row['promised']:8.1f} {row['paid']:6.1f} {row['rule']:6.1f}"
            f"   {row['nothing']:7.1f}   {row['paid_beats_nothing']} and"
            f" {row['rule_beats_nothing']} of {row['splits']}"
        )


if __name__ == "__main__":
    main()
