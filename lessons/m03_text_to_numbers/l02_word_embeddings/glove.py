"""Real word vectors: GloVe, trained on 6 billion words, with nearest neighbours and analogies.

Our own word2vec sees about 1.6 million words. GloVe (Pennington, Socher and Manning,
2014) was trained on Wikipedia plus news text, 6 billion words in all, and is free to
use. Its 400,000 vectors of 300 numbers each are what the page's word map shows.

    uv run python -m lessons.m03_text_to_numbers.l02_word_embeddings.glove

The first run downloads the vectors from the Hugging Face Hub (480 MB, cached).
"""

from __future__ import annotations

import json

import numpy as np
from huggingface_hub import hf_hub_download
from safetensors import safe_open

from lessons.m03_text_to_numbers.l02_word_embeddings.word2vec import analogy, nearest, normalize

GLOVE = "NeuML/glove-6B"  # glove.6B.300d from nlp.stanford.edu/projects/glove, repackaged


# region: load
def load_glove(num_words: int = 50_000) -> tuple[list[str], np.ndarray]:
    """The ``num_words`` most frequent words of GloVe and their vectors, (num_words, 300)."""
    with open(hf_hub_download(GLOVE, "vocab.json"), encoding="utf-8") as f:
        word_to_row = json.load(f)["tokens"]  # words are stored most frequent first
    words = list(word_to_row)[:num_words]
    with safe_open(hf_hub_download(GLOVE, "model.safetensors"), framework="np") as f:
        vectors = f.get_slice("vectors")[:num_words]  # reads only the rows we ask for
    return words, vectors


# endregion


def main() -> None:
    # region: use
    words, vectors = load_glove()
    unit = normalize(vectors)  # rows of length 1: a dot product is now a cosine similarity
    row = {word: i for i, word in enumerate(words)}

    top, similarity = nearest(unit[row["king"]], unit, k=5, exclude=(row["king"],))
    print("nearest to king:", [(words[i], round(float(s), 2)) for i, s in zip(top, similarity)])

    # "man is to king as woman is to ?"  ->  king - man + woman
    top, similarity = analogy(row["man"], row["king"], row["woman"], unit, k=3)
    print("king - man + woman:", [(words[i], round(float(s), 2)) for i, s in zip(top, similarity)])
    # endregion

    for a, b, c in [
        ("france", "paris", "japan"),
        ("big", "bigger", "small"),
        ("walk", "walked", "go"),
    ]:
        top, _ = analogy(row[a], row[b], row[c], unit, k=3)
        print(f"{b} - {a} + {c}:", [words[i] for i in top])


if __name__ == "__main__":
    main()
