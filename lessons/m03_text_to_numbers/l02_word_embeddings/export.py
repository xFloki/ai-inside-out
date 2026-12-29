"""Write the data the word-embeddings page shows.

    uv run python -m lessons.m03_text_to_numbers.l02_word_embeddings.export

Writes to ``web/public/data/m03_text_to_numbers/l02_word_embeddings/``:

* ``training``        our from-scratch word2vec: loss curve and snapshots of the vectors
* ``glove_map``       10,000 real GloVe words with a 2D position each
* ``glove_neighbors`` the 8 nearest neighbors of each of those words (in all 300 dimensions)
* ``glove_vectors``   the 300-dimensional vectors themselves, as 8-bit integers
* ``analogies``       analogy questions answered by GloVe and by our model, and the
                      similarities used as examples in the text

Needs the checkpoint written by ``train.py`` (it trains one if none exists, about 3
minutes on 4 CPU cores) and the GloVe vectors (480 MB download, cached). The 2D map takes a minute.
"""

from __future__ import annotations

import numpy as np
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m03_text_to_numbers.l02_word_embeddings import train as train_script
from lessons.m03_text_to_numbers.l02_word_embeddings.glove import GLOVE, load_glove
from lessons.m03_text_to_numbers.l02_word_embeddings.word2vec import analogy, nearest, normalize

LESSON = "m03_text_to_numbers/l02_word_embeddings"
SEED = 0
MAP_WORDS = 10_000
NEIGHBORS = 8

# Words whose neighbors the page follows while our model trains.
PROBES = ["king", "france", "january", "two", "red", "river", "music", "football", "university"]

# Hand-picked groups of words, to see whether training pulls each group together.
GROUPS = {
    "numbers": ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"],
    "months": ["january", "february", "march", "april", "june", "july", "august", "september",
               "october", "november", "december"],
    "countries": ["france", "germany", "italy", "spain", "japan", "china", "russia", "india",
                  "canada", "australia"],
    "family": ["father", "mother", "son", "daughter", "brother", "sister", "wife", "husband"],
    "music": ["song", "album", "band", "singer", "guitar", "piano", "concert", "lyrics"],
    "sport": ["football", "basketball", "baseball", "hockey", "league", "season", "coach",
              "championship"],
    "war": ["army", "navy", "battle", "troops", "infantry", "regiment", "commander", "attack"],
    "nature": ["river", "lake", "mountain", "valley", "forest", "island", "coast", "sea"],
}  # fmt: skip

# Pairs that stand in the same relationship. Every two pairs of a family make a question:
# "france is to paris as japan is to ?".
ANALOGY_FAMILIES = {
    "capital": [("france", "paris"), ("japan", "tokyo"), ("italy", "rome"), ("germany", "berlin"),
                ("spain", "madrid"), ("russia", "moscow"), ("china", "beijing"), ("egypt", "cairo")],
    "nationality": [("france", "french"), ("germany", "german"), ("italy", "italian"),
                    ("spain", "spanish"), ("japan", "japanese"), ("china", "chinese"),
                    ("russia", "russian"), ("brazil", "brazilian")],
    "gender": [("man", "woman"), ("king", "queen"), ("brother", "sister"), ("father", "mother"),
               ("uncle", "aunt"), ("son", "daughter"), ("husband", "wife"), ("boy", "girl")],
    "comparative": [("big", "bigger"), ("small", "smaller"), ("good", "better"), ("long", "longer"),
                    ("strong", "stronger"), ("high", "higher"), ("old", "older"), ("large", "larger")],
    "past tense": [("walk", "walked"), ("go", "went"), ("take", "took"), ("see", "saw"),
                   ("play", "played"), ("say", "said"), ("make", "made"), ("write", "wrote")],
    "plural": [("car", "cars"), ("child", "children"), ("man", "men"), ("woman", "women"),
               ("city", "cities"), ("country", "countries"), ("year", "years"), ("house", "houses")],
}  # fmt: skip

# Word pairs whose similarity the text quotes.
SIMILARITY_EXAMPLES = [
    ("king", "queen"), ("king", "prince"), ("king", "man"), ("king", "banana"),
    ("cat", "dog"), ("cat", "kitten"), ("cat", "car"), ("coffee", "tea"), ("coffee", "democracy"),
    ("good", "bad"), ("hot", "cold"), ("paris", "france"), ("paris", "tokyo"),
]  # fmt: skip

# The pairs drawn in the "same direction" figure.
OFFSET_FIGURES = {
    "capital": ["france", "paris", "japan", "tokyo", "italy", "rome", "germany", "berlin",
                "spain", "madrid", "russia", "moscow", "china", "beijing", "egypt", "cairo"],
    "gender": ["man", "woman", "king", "queen", "brother", "sister", "father", "mother",
               "actor", "actress", "son", "daughter", "husband", "wife", "boy", "girl"],
}  # fmt: skip


def load_checkpoint() -> dict:
    """The checkpoint written by ``train.py``. Trains first if there is none yet."""
    if not train_script.checkpoint_path().exists():
        train_script.main()
    with np.load(train_script.checkpoint_path()) as checkpoint:
        return {key: checkpoint[key] for key in checkpoint.files}


def neighbor_list(word: str, words: list[str], unit: np.ndarray, k: int) -> list[list]:
    row = words.index(word)
    top, similarity = nearest(unit[row], unit, k=k, exclude=(row,))
    return [[words[i], float(s)] for i, s in zip(top, similarity)]


def export_training(checkpoint: dict) -> tuple[list[str], np.ndarray]:
    words = [str(w) for w in checkpoint["words"]]
    snapshots = checkpoint["snapshots"].astype(np.float32)  # (snapshots, vocab, dim)
    steps = checkpoint["snapshot_steps"]
    row = {word: i for i, word in enumerate(words)}

    # Neighbors of the probe words at every snapshot.
    probes = {
        word: [neighbor_list(word, words, normalize(snapshot), k=6) for snapshot in snapshots]
        for word in PROBES
    }

    # A 2D view of the hand-picked groups. The two axes are the principal components of
    # the *final* vectors, and every snapshot is drawn on those same axes.
    group_words = [word for group in GROUPS.values() for word in group]
    group_rows = [row[word] for word in group_words]
    pca = PCA(n_components=2, random_state=SEED).fit(normalize(snapshots[-1][group_rows]))
    positions = [pca.transform(normalize(snapshot[group_rows])) for snapshot in snapshots]

    loss = checkpoint["loss_curve"]
    payload = {
        "corpus": "WikiText-2 (training split)",
        "corpus_words": int(checkpoint["corpus_words"]),
        "vocab_size": len(words),
        "dim": int(snapshots.shape[2]),
        "window": train_script.WINDOW,
        "negatives": train_script.NEGATIVES,
        "epochs": train_script.EPOCHS,
        "batch_size": train_script.BATCH_SIZE,
        "learning_rate": train_script.LEARNING_RATE,
        "total_steps": int(checkpoint["total_steps"]),
        "loss": {"every": train_script.LOSS_EVERY, "values": loss},
        "snapshot_steps": steps,
        "probes": probes,
        "groups": [
            {"name": name, "words": members, "start": group_words.index(members[0])}
            for name, members in GROUPS.items()
        ],
        "group_words": group_words,
        "group_positions": positions,  # (S, words, 2)
        "explained_variance": pca.explained_variance_ratio_,
    }
    write_json(LESSON, "training", payload, seed=SEED, digits=4)
    return words, normalize(snapshots[-1])


def select_map_words(words: list[str]) -> list[int]:
    """Rows of the most frequent GloVe entries that are plain lower-case words."""
    needed = {w for family in ANALOGY_FAMILIES.values() for pair in family for w in pair}
    needed |= {w for pair in SIMILARITY_EXAMPLES for w in pair}
    rows = [i for i, w in enumerate(words) if w.isascii() and w.isalpha() and len(w) > 1]
    chosen = rows[:MAP_WORDS]
    missing = sorted(needed - {words[i] for i in chosen})
    extra = [words.index(w) for w in missing]
    return sorted(chosen[: MAP_WORDS - len(extra)] + extra)


def export_glove() -> tuple[list[str], np.ndarray]:
    all_words, all_vectors = load_glove(60_000)
    rows = select_map_words(all_words)
    words = [all_words[i] for i in rows]
    unit = normalize(all_vectors[rows])  # (N, 300)

    # 2D positions for the map: t-SNE keeps close words close, at the price of
    # meaningless axes and distorted long distances.
    reduced = PCA(n_components=50, random_state=SEED).fit_transform(unit)
    xy = TSNE(n_components=2, perplexity=30, init="pca", random_state=SEED).fit_transform(reduced)
    xy = (xy - xy.mean(axis=0)) / np.abs(xy).max()  # centered, inside [-1, 1]

    similarity = unit @ unit.T  # (N, N) cosine similarity of every pair
    np.fill_diagonal(similarity, -np.inf)
    neighbors = np.argsort(-similarity, axis=1)[:, :NEIGHBORS]  # (N, 8)
    neighbor_similarity = np.take_along_axis(similarity, neighbors, axis=1)

    # 8-bit vectors: every number becomes an integer from -127 to 127.
    scale = float(np.abs(unit).max())
    quantized = np.round(unit / scale * 127).astype(np.int8)
    restored = normalize(quantized.astype(np.float32))
    sample = restored[:2000] @ restored.T
    max_error = float(np.abs(sample - unit[:2000] @ unit.T).max())

    meta = {"source": GLOVE, "words": len(words), "dim": unit.shape[1]}
    write_json(LESSON, "glove_map", {"words": words, "xy": xy}, seed=SEED, digits=4, meta=meta)
    write_tensors(
        LESSON, "glove_neighbors", {"index": neighbors}, dtype="int16", seed=SEED, meta=meta
    )
    write_tensors(
        LESSON,
        "glove_neighbor_similarity",
        {"similarity": np.round(neighbor_similarity * 100)},
        dtype="int8",
        seed=SEED,
        meta={**meta, "unit": "cosine similarity times 100"},
    )
    write_tensors(
        LESSON,
        "glove_vectors",
        {"vectors": quantized},
        dtype="int8",
        seed=SEED,
        meta={**meta, "scale": scale / 127, "max_cosine_error": round(max_error, 4)},
    )
    return words, unit


def answer_analogies(words: list[str], unit: np.ndarray) -> dict:
    """Ask every question of every family; return the answers and the score per family."""
    row = {word: i for i, word in enumerate(words)}
    families = {}
    for name, pairs in ANALOGY_FAMILIES.items():
        known = [(a, b) for a, b in pairs if a in row and b in row]
        questions = []
        for a, b in known:
            for c, d in known:
                if (a, b) == (c, d):
                    continue
                top, _ = analogy(row[a], row[b], row[c], unit, k=3)
                answers = [words[i] for i in top]
                questions.append({"a": a, "b": b, "c": c, "expected": d, "answers": answers})
        correct = sum(q["answers"][0] == q["expected"] for q in questions)
        families[name] = {
            "pairs_known": len(known),
            "pairs": len(pairs),
            "questions": len(questions),
            "correct": correct,
            "examples": questions[:: max(1, len(questions) // 6)][:6],
        }
    return families


def analogy_rank(a: str, b: str, c: str, answer: str, words: list[str], unit: np.ndarray) -> int:
    """Place of ``answer`` (1 = first) among the replies to "a is to b as c is to ?"."""
    index = {word: i for i, word in enumerate(words)}
    ranking, _ = analogy(index[a], index[b], index[c], unit, k=len(words))
    return int(np.flatnonzero(ranking == index[answer])[0]) + 1


def export_analogies(
    ours: tuple[list[str], np.ndarray], glove: tuple[list[str], np.ndarray]
) -> None:
    words, unit = glove
    row = {word: i for i, word in enumerate(words)}
    similarities = [
        {"a": a, "b": b, "cosine": float(unit[row[a]] @ unit[row[b]])}
        for a, b in SIMILARITY_EXAMPLES
    ]
    figures = {}
    for name, members in OFFSET_FIGURES.items():
        rows = unit[[row[w] for w in members]]  # (16, 300), consecutive words form a pair
        pca = PCA(n_components=2, random_state=SEED).fit(rows)
        # How alike the eight steps really are, measured in all 300 dimensions.
        offsets = normalize(rows[1::2] - rows[0::2])  # (8, 300)
        cosines = offsets @ offsets.T
        figures[name] = {
            "words": members,
            "xy": pca.transform(rows),
            "explained": float(pca.explained_variance_ratio_.sum()),
            "offset_cosine_mean": float(cosines[np.triu_indices(len(offsets), k=1)].mean()),
            "offset_cosine_first": float(cosines[0, 1]),  # first pair against second pair
        }
    king = neighbor_list("king", words, unit, k=8)
    payload = {
        "similarities": similarities,
        "king_neighbors": king,
        "offset_figures": figures,
        "nurse_rank": {
            "man_to_woman": analogy_rank("man", "woman", "doctor", "nurse", words, unit),
            "woman_to_man": analogy_rank("woman", "man", "doctor", "nurse", words, unit),
        },
        "glove": answer_analogies(words, unit),
        "ours": answer_analogies(*ours),
        "our_neighbors": {w: neighbor_list(w, ours[0], ours[1], k=6) for w in PROBES},
        "glove_neighbors": {w: neighbor_list(w, words, unit, k=6) for w in PROBES},
    }
    write_json(LESSON, "analogies", payload, seed=SEED, digits=4)


def main() -> None:
    seed_everything(SEED)
    ours = export_training(load_checkpoint())
    glove = export_glove()
    export_analogies(ours, glove)
    print(f"Wrote data for {LESSON}")


if __name__ == "__main__":
    main()
