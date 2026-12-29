"""The same judgment with scikit-learn, which also picks the threshold.

uv run python -m lessons.m01_learning_from_data.l05_judging_a_detector.with_sklearn
"""

from __future__ import annotations

from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, make_scorer
from sklearn.model_selection import TunedThresholdClassifierCV
from sklearn.pipeline import make_pipeline

from lessons.m01_learning_from_data.l05_judging_a_detector.messages import load_messages, split


# region: tuned
def saved(is_spam, alarm) -> float:
    """Minus the bill: missed spam 1, lost message 10."""
    table = confusion_matrix(is_spam, alarm)
    (_, false_alarms), (missed, _) = table
    return -(missed * 1 + false_alarms * 10)


def tuned_detector() -> TunedThresholdClassifierCV:
    detector = make_pipeline(
        CountVectorizer(binary=True, min_df=2),
        LogisticRegression(max_iter=1000),
    )
    # Tries thresholds on held-out folds, then trains on all.
    return TunedThresholdClassifierCV(
        detector,
        scoring=make_scorer(saved),
        cv=5,
    )


# endregion


def main() -> None:
    train, _, test = split(load_messages())
    detector = tuned_detector().fit(train.texts, train.is_spam)
    alarm = detector.predict(test.texts)
    print(f"chosen threshold: {detector.best_threshold_:.0%}")
    print(classification_report(test.is_spam, alarm, target_names=["real", "spam"], digits=3))


if __name__ == "__main__":
    main()
