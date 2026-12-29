"""Train our from-scratch word2vec on WikiText-2 and save a checkpoint.

    uv run python -m lessons.m03_text_to_numbers.l02_word_embeddings.train

Corpus: the training split of WikiText-2 (Merity et al., 2016), about 600 Wikipedia
articles, 1.6 million words after clean-up (10 MB download, cached; text under CC BY-SA).
Takes about 3 minutes on 4 CPU cores, no GPU. The checkpoint goes to ``.cache/`` and holds the
final vectors plus snapshots taken along the way, so the page can replay the training.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

import numpy as np

from lessons.common.data import cache_dir, fetch
from lessons.common.seeds import seed_everything
from lessons.m03_text_to_numbers.l02_word_embeddings.word2vec import (
    build_vocab,
    nearest,
    normalize,
    train,
)

WIKITEXT2_URL = (
    "https://raw.githubusercontent.com/pytorch/examples/main/"
    "word_language_model/data/wikitext-2/train.txt"
)
WIKITEXT2_SHA256 = "9e9fa1ad55b1c2c95b08e37dd8e653f638fac2c6de904b79e813611eefbc985f"

SEED = 0
DIM = 64
WINDOW = 5
NEGATIVES = 5
EPOCHS = 3
BATCH_SIZE = 1024
LEARNING_RATE = 0.025
MIN_COUNT = 5
# Fractions of the run at which a snapshot of every vector is kept.
SNAPSHOT_AT = (0.0, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0)
LOSS_EVERY = 100


def checkpoint_path() -> Path:
    return cache_dir() / "m03_l02_word2vec.npz"


# region: corpus
def load_corpus() -> list[str]:
    """WikiText-2 as a flat list of lower-case words (letters only)."""
    path = fetch(WIKITEXT2_URL, "wikitext2_train.txt", sha256=WIKITEXT2_SHA256)
    text = path.read_text(encoding="utf-8").lower().replace("<unk>", " ")
    return re.findall(r"[a-z]+", text)


# endregion


def main() -> None:
    rng = seed_everything(SEED)
    tokens = load_corpus()
    words, counts = build_vocab(tokens, min_count=MIN_COUNT)
    word_to_id = {word: i for i, word in enumerate(words)}
    ids = np.array([word_to_id[t] for t in tokens if t in word_to_id])
    print(f"{len(tokens):,} words in the corpus, {len(words):,} in the vocabulary")

    snapshots: list[np.ndarray] = []
    snapshot_steps: list[int] = []
    started = time.time()

    def on_step(step, total_steps, model):
        if not snapshot_steps:
            wanted.update(round(fraction * total_steps) for fraction in SNAPSHOT_AT)
        if step in wanted:
            snapshots.append(
                model.W_in.astype(np.float16)
            )  # (vocab, dim), half precision to save disk
            snapshot_steps.append(step)
        if step % 2000 == 0:
            print(f"step {step:6,} / {total_steps:,}  {time.time() - started:4.0f} s", flush=True)

    wanted: set[int] = set()
    model, losses = train(
        ids,
        counts,
        dim=DIM,
        window=WINDOW,
        negatives=NEGATIVES,
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        lr=LEARNING_RATE,
        rng=rng,
        on_step=on_step,
    )
    # The loss of single steps is noisy: keep one average per LOSS_EVERY steps.
    usable = len(losses) // LOSS_EVERY * LOSS_EVERY
    loss_curve = np.array(losses[:usable]).reshape(-1, LOSS_EVERY).mean(axis=1)

    np.savez_compressed(
        checkpoint_path(),
        words=np.array(words),
        counts=counts,
        snapshots=np.stack(snapshots),  # (snapshots, vocab, dim)
        snapshot_steps=np.array(snapshot_steps),
        total_steps=np.array(len(losses)),
        loss_curve=loss_curve.astype(np.float32),
        seconds=np.array(time.time() - started),
        corpus_words=np.array(len(tokens)),
    )
    print(f"Saved {checkpoint_path()} after {time.time() - started:.0f} s")

    unit = normalize(model.W_in)
    for probe in ("two", "france"):
        top, _ = nearest(unit[word_to_id[probe]], unit, k=4, exclude=(word_to_id[probe],))
        print(f"nearest to {probe}: {[words[i] for i in top]}")


if __name__ == "__main__":
    main()
