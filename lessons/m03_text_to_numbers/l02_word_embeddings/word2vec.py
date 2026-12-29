"""word2vec from scratch: skip-gram with negative sampling (SGNS) in NumPy.

The idea in one line: slide a window over text, and train a tiny model to tell real
(word, neighbor) pairs from made-up ones. Nobody tells the model what words mean. To
do the job it has to put words that keep the same company close together.

The model is two tables of vectors and nothing else:

    W_in[w]    the vector of word w when it is the center of the window   (vocab, dim)
    W_out[w]   the vector of word w when it is a neighbor, or "context"  (vocab, dim)

The score of a pair is a dot product, ``W_in[center] · W_out[context]``, squashed to a
probability with a sigmoid. After training, ``W_in`` is what people call the word vectors.

Paper: "Distributed Representations of Words and Phrases and their Compositionality",
Mikolov, Sutskever, Chen, Corrado and Dean, 2013.

Run a 3-second demo on a made-up corpus:

    uv run python -m lessons.m03_text_to_numbers.l02_word_embeddings.word2vec
"""

from __future__ import annotations

from collections import Counter

import numpy as np

from lessons.common.seeds import seed_everything


# region: vocab
def build_vocab(tokens: list[str], min_count: int = 5) -> tuple[list[str], np.ndarray]:
    """Words that occur at least ``min_count`` times, most frequent first, with counts."""
    frequent = [(w, c) for w, c in Counter(tokens).most_common() if c >= min_count]
    words = [w for w, _ in frequent]
    counts = np.array([c for _, c in frequent], dtype=np.int64)
    return words, counts


def subsample(ids: np.ndarray, counts: np.ndarray, rng: np.random.Generator, t: float = 1e-4):
    """Randomly drop very frequent words ("the", "of"): they say little about their neighbors.

    A word with relative frequency f is kept with probability sqrt(t / f), capped at 1.
    """
    frequency = counts / counts.sum()
    keep_probability = np.minimum(1.0, np.sqrt(t / frequency))
    return ids[rng.random(len(ids)) < keep_probability[ids]]


# endregion


# region: pairs
def training_pairs(ids: np.ndarray, window: int) -> tuple[np.ndarray, np.ndarray]:
    """Every (center, context) pair: each word with each neighbor up to ``window`` away."""
    centers, contexts = [], []
    for offset in range(1, window + 1):
        centers += [ids[:-offset], ids[offset:]]  # the neighbor to the right, then to the left
        contexts += [ids[offset:], ids[:-offset]]
    return np.concatenate(centers), np.concatenate(contexts)


def noise_distribution(counts: np.ndarray) -> np.ndarray:
    """Where the made-up neighbors come from: word frequency raised to the power 3/4.

    The power flattens the distribution, so rare words are picked a little more often
    than their frequency alone would give.
    """
    weights = counts**0.75
    return weights / weights.sum()


# endregion


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


# region: model
class SkipGram:
    """Two tables of vectors, one training rule."""

    def __init__(self, vocab_size: int, dim: int, rng: np.random.Generator):
        # float32 halves the memory and is plenty of precision for this.
        self.W_in = rng.uniform(-0.5 / dim, 0.5 / dim, size=(vocab_size, dim)).astype(np.float32)
        self.W_out = np.zeros((vocab_size, dim), dtype=np.float32)  # both tables are (vocab, dim)

    def loss_and_gradients(self, center: np.ndarray, targets: np.ndarray):
        """Loss of a batch, and its gradient with respect to the vectors involved.

        ``center`` (batch,) holds word ids. ``targets`` (batch, 1 + K) holds, for each center,
        the real neighbor in column 0 and K made-up ("negative") words after it.
        """
        v = self.W_in[center]  # (batch, dim)
        u = self.W_out[targets]  # (batch, 1 + K, dim)
        scores = np.einsum("bd,bkd->bk", v, u)  # (batch, 1 + K) dot product of each pair
        p = sigmoid(scores)  # probability that each pair is real
        labels = np.zeros_like(p)
        labels[:, 0] = 1.0  # only column 0 is a real pair

        # Binary cross-entropy: -log p for the real pair, -log(1 - p) for the made-up ones.
        loss = -(np.log(p[:, 0] + 1e-10) + np.log(1.0 - p[:, 1:] + 1e-10).sum(axis=1)).mean()

        error = p - labels  # (batch, 1 + K) the gradient of the loss with respect to each score
        grad_v = np.einsum("bk,bkd->bd", error, u)  # (batch, dim)
        grad_u = error[:, :, None] * v[:, None, :]  # (batch, 1 + K, dim)
        return loss, grad_v, grad_u

    def train_step(self, center: np.ndarray, targets: np.ndarray, lr: float) -> float:
        """One step of stochastic gradient descent on a batch. Returns the loss before it."""
        loss, grad_v, grad_u = self.loss_and_gradients(center, targets)
        # np.add.at adds up the updates of a word that appears several times in the batch.
        np.add.at(self.W_in, center, -lr * grad_v)
        np.add.at(self.W_out, targets, -lr * grad_u)
        return float(loss)


# endregion


# region: train
def train(
    ids: np.ndarray,
    counts: np.ndarray,
    *,
    dim: int = 64,
    window: int = 5,
    negatives: int = 5,
    epochs: int = 3,
    batch_size: int = 1024,
    lr: float = 0.025,
    subsample_t: float = 1e-4,
    rng: np.random.Generator,
    on_step=None,
) -> tuple[SkipGram, list[float]]:
    """Train a skip-gram model on a corpus given as an array of word ids.

    Returns the model and the loss of every step. ``on_step(step, total_steps, model)``,
    if given, is called before every update and once more after the last one.
    """
    model = SkipGram(len(counts), dim, rng)
    noise = noise_distribution(counts)
    centers, contexts = training_pairs(subsample(ids, counts, rng, subsample_t), window)
    steps_per_epoch = len(centers) // batch_size
    total_steps = epochs * steps_per_epoch
    losses = []
    for step in range(total_steps):
        if on_step is not None:
            on_step(step, total_steps, model)
        if step % steps_per_epoch == 0:
            order = rng.permutation(len(centers))  # a new random order for every epoch
        start = (step % steps_per_epoch) * batch_size
        batch = order[start : start + batch_size]
        made_up = rng.choice(len(counts), size=(batch_size, negatives), p=noise)
        targets = np.concatenate([contexts[batch][:, None], made_up], axis=1)  # (batch, 1 + K)
        step_lr = lr * (1.0 - step / total_steps)  # the learning rate decays linearly to zero
        losses.append(model.train_step(centers[batch], targets, step_lr))
    if on_step is not None:
        on_step(total_steps, total_steps, model)
    return model, losses


# endregion


# region: neighbors
def normalize(vectors: np.ndarray) -> np.ndarray:
    """Scale every row to length 1, so a dot product between rows is a cosine similarity."""
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True).clip(min=1e-12)


def nearest(
    query: np.ndarray, unit_vectors: np.ndarray, k: int = 10, exclude: tuple[int, ...] = ()
):
    """Indices and cosine similarities of the ``k`` rows most similar to ``query``."""
    similarity = unit_vectors @ (query / np.linalg.norm(query))  # (vocab,)
    similarity[list(exclude)] = -np.inf
    top = np.argsort(-similarity)[:k]
    return top, similarity[top]


def analogy(a: int, b: int, c: int, unit_vectors: np.ndarray, k: int = 5):
    """ "a is to b as c is to ?": the words nearest to ``b - a + c``, leaving out a, b and c."""
    target = unit_vectors[b] - unit_vectors[a] + unit_vectors[c]
    return nearest(target, unit_vectors, k=k, exclude=(a, b, c))


# endregion


def toy_corpus(rng: np.random.Generator, sentences: int = 3000) -> list[str]:
    """A made-up corpus with two topics that never mix: pets and vehicles."""
    pets = ["cat", "dog", "kitten", "puppy", "purrs", "barks", "fur", "paw", "pet", "vet"]
    cars = ["car", "truck", "engine", "wheel", "road", "drives", "fuel", "brake", "garage", "tire"]
    tokens: list[str] = []
    for _ in range(sentences):
        topic = pets if rng.random() < 0.5 else cars
        tokens += list(rng.choice(topic, size=6))
    return tokens


def main() -> None:
    rng = seed_everything(0)
    tokens = toy_corpus(rng)
    words, counts = build_vocab(tokens, min_count=1)
    word_to_id = {w: i for i, w in enumerate(words)}
    ids = np.array([word_to_id[t] for t in tokens])

    # subsample_t=1 keeps every word: this corpus has no "the" to thin out.
    model, losses = train(
        ids,
        counts,
        dim=16,
        window=2,
        negatives=3,
        epochs=1,
        batch_size=64,
        lr=0.1,
        subsample_t=1.0,
        rng=rng,
    )
    for step in range(0, len(losses), 200):
        print(f"step {step:4d}  loss {np.mean(losses[step : step + 200]):.3f}")

    unit = normalize(model.W_in)
    for word in ["cat", "car"]:
        top, similarity = nearest(unit[word_to_id[word]], unit, k=4, exclude=(word_to_id[word],))
        print(word, "->", ", ".join(f"{words[i]} ({s:.2f})" for i, s in zip(top, similarity)))


if __name__ == "__main__":
    main()
