"""Tests for the from-scratch word2vec: hand-computed values, PyTorch's gradients, real data."""

from __future__ import annotations

import numpy as np
import torch

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import make_rng
from lessons.m03_text_to_numbers.l02_word_embeddings.export import LESSON
from lessons.m03_text_to_numbers.l02_word_embeddings.word2vec import (
    SkipGram,
    analogy,
    build_vocab,
    nearest,
    noise_distribution,
    normalize,
    subsample,
    toy_corpus,
    train,
    training_pairs,
)


def test_vocab_is_sorted_by_frequency_and_drops_rare_words():
    words, counts = build_vocab(["a", "b", "a", "c", "a", "b", "d"], min_count=2)
    assert words == ["a", "b"]
    assert counts.tolist() == [3, 2]


def test_training_pairs_by_hand():
    # Words 0 1 2 with a window of 1: 0-1 and 1-2, each in both directions.
    centers, contexts = training_pairs(np.array([0, 1, 2]), window=1)
    assert sorted(zip(centers.tolist(), contexts.tolist())) == [(0, 1), (1, 0), (1, 2), (2, 1)]
    centers, _ = training_pairs(np.arange(10), window=2)
    assert len(centers) == 2 * (9 + 8)  # 9 pairs one apart, 8 pairs two apart, both directions


def test_noise_distribution_flattens_frequencies():
    p = noise_distribution(np.array([16, 1]))
    assert np.allclose(p, [8 / 9, 1 / 9])  # 16 ** 0.75 = 8, so 16:1 becomes 8:1


def test_subsample_thins_out_only_the_frequent_word():
    counts = np.array([9_990, 10])
    ids = np.array([0] * 9_990 + [1] * 10)
    kept = subsample(ids, counts, make_rng(0), t=1e-3)
    assert (kept == 1).sum() == 10  # frequency 0.001: keep probability sqrt(1) = 1
    assert 200 < (kept == 0).sum() < 450  # keep probability sqrt(0.001 / 0.999) = 0.032


def test_loss_of_an_untrained_model_is_known():
    model = SkipGram(vocab_size=10, dim=4, rng=make_rng(0))
    targets = np.array([[1, 2, 3, 4], [5, 6, 7, 8]])  # 1 real + 3 made-up per row
    loss, _, _ = model.loss_and_gradients(np.array([0, 9]), targets)
    # W_out starts at zero, so every score is 0 and every probability 0.5: 4 x ln 2.
    assert np.isclose(loss, 4 * np.log(2), atol=1e-6)


def test_gradients_agree_with_pytorch_autograd():
    rng = make_rng(1)
    model = SkipGram(vocab_size=12, dim=5, rng=rng)
    model.W_in = rng.normal(size=(12, 5)).astype(np.float32)
    model.W_out = rng.normal(size=(12, 5)).astype(np.float32)
    center = np.array([0, 3, 7])
    targets = np.array([[1, 2, 4], [5, 6, 8], [9, 10, 11]])
    loss, grad_v, grad_u = model.loss_and_gradients(center, targets)

    v = torch.tensor(model.W_in[center], requires_grad=True)  # (batch, dim)
    u = torch.tensor(model.W_out[targets], requires_grad=True)  # (batch, 1 + K, dim)
    scores = torch.einsum("bd,bkd->bk", v, u)
    labels = torch.zeros_like(scores)
    labels[:, 0] = 1.0
    torch_loss = torch.nn.functional.binary_cross_entropy_with_logits(
        scores, labels, reduction="sum"
    )
    torch_loss.backward()

    assert np.isclose(loss * len(center), torch_loss.item(), rtol=1e-5)
    assert np.allclose(grad_v, v.grad.numpy(), atol=1e-5)
    assert np.allclose(grad_u, u.grad.numpy(), atol=1e-5)


def test_a_training_step_lowers_the_loss_on_its_batch():
    rng = make_rng(2)
    model = SkipGram(vocab_size=20, dim=8, rng=rng)
    model.W_out = rng.normal(scale=0.1, size=(20, 8)).astype(np.float32)
    center = rng.integers(0, 20, size=16)
    targets = rng.integers(0, 20, size=(16, 4))
    before = model.train_step(center, targets, lr=0.1)
    after, _, _ = model.loss_and_gradients(center, targets)
    assert after < before


def test_updates_of_a_repeated_word_add_up():
    def moved(center):
        model = SkipGram(vocab_size=4, dim=3, rng=make_rng(3))
        model.W_out[:] = 1.0
        start = model.W_in[0].copy()
        model.train_step(np.array(center), np.array([[1, 2]] * len(center)), lr=0.1)
        return model.W_in[0] - start

    assert np.allclose(moved([0, 0]), 2 * moved([0]), rtol=1e-5)


def test_training_pulls_words_of_a_topic_together():
    rng = make_rng(0)
    tokens = toy_corpus(rng)
    words, counts = build_vocab(tokens, min_count=1)
    row = {word: i for i, word in enumerate(words)}
    ids = np.array([row[t] for t in tokens])
    model, losses = train(
        ids, counts, dim=16, window=2, negatives=3, epochs=1, batch_size=64, lr=0.1,
        subsample_t=1.0, rng=rng,
    )  # fmt: skip
    assert np.mean(losses[-100:]) < np.mean(losses[:100])
    unit = normalize(model.W_in)
    assert unit[row["cat"]] @ unit[row["dog"]] > 0.8
    assert unit[row["cat"]] @ unit[row["car"]] < 0.5
    top, _ = nearest(unit[row["engine"]], unit, k=9, exclude=(row["engine"],))
    cars = {"car", "truck", "wheel", "road", "drives", "fuel", "brake", "garage", "tire"}
    assert {words[i] for i in top} == cars


def test_nearest_and_analogy_on_vectors_you_can_draw():
    words = ["man", "woman", "king", "queen", "apple"]
    vectors = np.array([[1, 0, 0], [0, 1, 0], [1, 0, 1], [0, 1, 1], [-1, -1, 0]], dtype=float)
    unit = normalize(vectors)
    assert np.allclose(np.linalg.norm(unit, axis=1), 1.0)
    top, similarity = nearest(unit[2], unit, k=2, exclude=(2,))
    assert [words[i] for i in top] == ["man", "queen"]
    assert np.allclose(similarity, [1 / np.sqrt(2), 0.5])  # cos 45°, then cos 60°
    top, _ = analogy(0, 2, 1, unit, k=1)  # man is to king as woman is to ?
    assert words[top[0]] == "queen"


# --- exported data: what the page shows ----------------------------------------------


def test_exported_training_run_learned_something():
    data = read_json(LESSON, "training")
    loss = data["loss"]["values"]
    assert loss[0] > 3.5  # near (1 + 5) x ln 2 = 4.16 at the start
    assert loss[-1] < 2.6
    assert data["snapshot_steps"][0] == 0
    assert data["snapshot_steps"][-1] == data["total_steps"]
    assert len(data["group_positions"]) == len(data["snapshot_steps"])
    first, last = data["probes"]["two"][0], data["probes"]["two"][-1]
    numbers = {"three", "four", "five", "six", "seven", "eight", "nine", "ten", "twelve"}
    assert not numbers & {word for word, _ in first[:3]}  # random vectors: no pattern yet
    assert {word for word, _ in last[:3]} <= numbers


def test_exported_glove_vectors_match_the_exported_neighbors():
    words = read_json(LESSON, "glove_map")["words"]
    vectors = read_tensors(LESSON, "glove_vectors")["vectors"]  # (N, 300) int8
    neighbors = read_tensors(LESSON, "glove_neighbors")["index"]
    stored = read_tensors(LESSON, "glove_neighbor_similarity")["similarity"]
    assert vectors.shape == (len(words), 300)
    assert neighbors.shape == stored.shape == (len(words), 8)

    unit = normalize(vectors.astype(np.float32))
    row = {word: i for i, word in enumerate(words)}
    king = row["king"]
    assert words[neighbors[king][0]] == "queen"
    recomputed = unit[neighbors[king]] @ unit[king]
    assert np.allclose(recomputed, stored[king] / 100, atol=0.02)  # 8 bits cost very little

    top, _ = analogy(row["man"], row["king"], row["woman"], unit, k=1)
    assert words[top[0]] == "queen"


def test_exported_analogy_scores_show_what_scale_buys():
    data = read_json(LESSON, "analogies")
    glove = sum(f["correct"] for f in data["glove"].values())
    ours = sum(f["correct"] for f in data["ours"].values())
    total = sum(f["questions"] for f in data["glove"].values())
    assert total == 6 * 8 * 7
    assert glove > 0.7 * total
    assert ours < glove
