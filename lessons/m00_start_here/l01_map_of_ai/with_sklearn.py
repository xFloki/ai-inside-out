"""Program 2 with scikit-learn: the learned word scores are a naive Bayes classifier.

uv run python -m lessons.m00_start_here.l01_map_of_ai.with_sklearn
"""

from __future__ import annotations

from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

from lessons.m00_start_here.l01_map_of_ai.three_programs import (
    TEST,
    TRAIN,
    learn_word_scores,
    learned,
)


# region: sklearn
def fit_with_sklearn(examples: list[tuple[str, str]]):
    """Count the words of each message, then fit naive Bayes with add-one smoothing.

    `token_pattern` keeps one-letter words such as "a", which the default drops.
    """
    messages = [message for message, _ in examples]
    labels = [label for _, label in examples]
    count_words = CountVectorizer(token_pattern=r"\S+")
    model = make_pipeline(count_words, MultinomialNB(alpha=1.0))
    return model.fit(messages, labels)


# endregion


def main() -> None:
    word_scores = learn_word_scores(TRAIN)
    model = fit_with_sklearn(TRAIN)
    print(f"{'message':28s} {'from scratch':13s} scikit-learn")
    for message, _ in TEST:
        print(f"{message:28s} {learned(message, word_scores):13s} {model.predict([message])[0]}")


if __name__ == "__main__":
    main()
