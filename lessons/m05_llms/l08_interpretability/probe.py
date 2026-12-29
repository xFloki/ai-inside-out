"""Probing: is a piece of information linearly readable from the residual stream?

The question here: at the last word of "The keys near the cabinet", does GPT-2
know that the subject ("keys") is plural? It needs to, to choose "are" over
"is". A probe is a small classifier trained on the stream to find out where
that information is available.

    uv run python -m lessons.m05_llms.l08_interpretability.probe
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression

from lessons.common.seeds import seed_everything
from lessons.m05_llms.l08_interpretability.logit_lens import encode, load_gpt2, residual_stream

NOUNS = [
    "key", "book", "teacher", "doctor", "picture", "letter", "author", "pilot", "farmer",
    "student", "window", "bottle", "dog", "girl", "boy", "car", "manager", "painter",
    "singer", "driver",
]  # fmt: skip
PREPOSITIONS = ["near", "behind", "next to", "beside"]


def build_sentences(n: int, rng: np.random.Generator) -> tuple[list[str], np.ndarray]:
    """Sentences like "The keys near the cabinet", and whether the subject is plural.

    The second noun is singular or plural independently of the first, so the last word
    alone says nothing about the label. No sentence appears twice, so none can end up
    both in training and in the test.
    """
    sentences, labels = [], []
    while len(sentences) < n:
        k = len(sentences)
        subject, other = (NOUNS[i] for i in rng.choice(len(NOUNS), size=2, replace=False))
        subject_plural, other_plural = k % 2 == 0, (k // 2) % 2 == 0
        preposition = PREPOSITIONS[int(rng.integers(len(PREPOSITIONS)))]
        sentence = (
            f"The {subject}{'s' * subject_plural} {preposition} the {other}{'s' * other_plural}"
        )
        if sentence not in sentences:
            sentences.append(sentence)
            labels.append(int(subject_plural))
    return sentences, np.array(labels)


def last_token_streams(model, tokenizer, sentences: list[str]) -> np.ndarray:
    """The residual stream at the last token of each sentence. ``(n, n_layer + 1, d_model)``."""
    return np.stack(
        [residual_stream(model, encode(tokenizer, s))[:, -1].numpy() for s in sentences]
    )


# region: probe
def probe_accuracy(
    features: np.ndarray, labels: np.ndarray, n_train: int, rng: np.random.Generator
) -> dict[str, list[float]]:
    """Train one linear classifier per layer; report accuracy on held-out sentences.

    ``control`` repeats the experiment with shuffled training labels. If it scores
    well above 50% on held-out sentences, something leaks from training to test.
    """
    shuffled = rng.permutation(labels[:n_train])
    real, control = [], []
    for layer in range(features.shape[1]):
        x = features[:, layer]
        x = (x - x[:n_train].mean(axis=0)) / (x[:n_train].std(axis=0) + 1e-6)
        for scores, y_train in ((real, labels[:n_train]), (control, shuffled)):
            classifier = LogisticRegression(max_iter=2000).fit(x[:n_train], y_train)
            scores.append(float(classifier.score(x[n_train:], labels[n_train:])))
    return {"real": real, "control": control}


# endregion


def main() -> None:
    rng = seed_everything(0)
    model, tokenizer = load_gpt2()
    sentences, labels = build_sentences(400, rng)
    print(f"{len(sentences)} sentences, for example {sentences[:4]}")
    features = last_token_streams(model, tokenizer, sentences)
    result = probe_accuracy(features, labels, n_train=300, rng=rng)
    print("\nIs the subject plural? Accuracy of a linear probe on 100 held-out sentences")
    for layer, (real, control) in enumerate(zip(result["real"], result["control"])):
        name = "embeddings" if layer == 0 else f"block {layer:2d}  "
        print(f"  {name}  {real:5.0%}   (shuffled labels: {control:4.0%})")


if __name__ == "__main__":
    main()
