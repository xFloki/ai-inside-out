"""Tests for compressing embeddings: values by hand, then the exported benchmark."""

from __future__ import annotations

import numpy as np

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m03_text_to_numbers.l04_embeddings_in_practice.benchmark import recall_at
from lessons.m03_text_to_numbers.l04_embeddings_in_practice.compress import (
    bytes_per_vector,
    hamming_distance,
    int8_ranges,
    normalize,
    search_binary,
    search_binary_rescored,
    search_float,
    search_int8,
    to_binary,
    to_int8,
    truncate,
)
from lessons.m03_text_to_numbers.l04_embeddings_in_practice.export import LESSON
from lessons.m03_text_to_numbers.l04_embeddings_in_practice.multimodal import (
    COLORS,
    SHAPES,
    draw,
    shape_points,
)


def test_truncate_keeps_the_first_numbers_and_renormalizes():
    vectors = np.array([[3.0, 4.0, 12.0]])  # length 13
    assert np.allclose(truncate(vectors, 2), [[0.6, 0.8]])  # (3, 4) has length 5
    assert np.allclose(truncate(vectors, 3), vectors / 13)


def test_int8_maps_each_dimension_range_onto_256_steps():
    corpus = np.array([[0.0, -1.0], [1.0, 1.0], [0.5, 0.0]])
    low, high = int8_ranges(corpus)
    assert low.tolist() == [0.0, -1.0]
    assert high.tolist() == [1.0, 1.0]
    stored = to_int8(corpus, low, high)
    assert stored.dtype == np.int8
    # Lowest value -> -128, highest -> 127, the middle of the range -> 128 steps up, minus 128.
    assert stored.tolist() == [[-128, -128], [127, 127], [0, 0]]
    assert to_int8(np.array([[5.0, -5.0]]), low, high).tolist() == [[127, -128]]  # clipped


def test_binary_keeps_one_bit_per_number():
    vectors = np.array([[0.5, -0.1, 0.2, 0.9, -0.3, -0.7, 0.0, 0.4]])
    bits = to_binary(vectors)
    assert bits.shape == (1, 1)
    assert bits.dtype == np.uint8
    assert bits[0, 0] == 0b10110001  # positive, negative, positive, positive, ...


def test_hamming_distance_counts_differing_bits():
    corpus_bits = np.array([[0b11110000], [0b00001111], [0b11110001]], dtype=np.uint8)
    query_bits = np.array([0b11110000], dtype=np.uint8)
    assert hamming_distance(query_bits, corpus_bits).tolist() == [0, 8, 1]


def test_bytes_per_vector():
    assert bytes_per_vector(384, "float32") == 1536
    assert bytes_per_vector(384, "int8") == 384
    assert bytes_per_vector(384, "binary") == 48
    assert bytes_per_vector(64, "binary") == 8


def clustered_vectors(rng, dim=64, clusters=20, per_cluster=10):
    """Unit vectors in tight groups, so that every search has clear right answers."""
    centers = rng.normal(size=(clusters, dim))
    points = centers[:, None, :] + 0.2 * rng.normal(size=(clusters, per_cluster, dim))
    return normalize(points.reshape(-1, dim).astype(np.float32))


def test_every_search_finds_the_row_itself_first():
    corpus = clustered_vectors(make_rng(0))
    low, high = int8_ranges(corpus)
    stored_int8, stored_bits = to_int8(corpus, low, high), to_binary(corpus)
    for row in (0, 57, 199):
        query = corpus[row]
        assert search_float(query, corpus, 3)[0] == row
        assert search_int8(query, stored_int8, low, high, 3)[0] == row
        assert search_binary(query, stored_bits, 3)[0] == row
        assert search_binary_rescored(query, stored_bits, 3)[0] == row


def test_int8_search_ranks_almost_like_float_search():
    corpus = clustered_vectors(make_rng(1))
    queries = clustered_vectors(make_rng(2))[:50]
    low, high = int8_ranges(corpus)
    stored = to_int8(corpus, low, high)
    same = [
        len(set(search_float(q, corpus, 10)) & set(search_int8(q, stored, low, high, 10)))
        for q in queries
    ]
    assert np.mean(same) > 9.5  # out of 10


def test_recall_at_k_by_hand():
    results = np.array([[4, 2, 9], [1, 0, 3], [7, 8, 5]])
    relevant = np.array([2, 5, 7])  # found at rank 2, not found, found at rank 1
    assert recall_at(results, relevant, 1) == 1 / 3
    assert recall_at(results, relevant, 3) == 2 / 3


def test_drawn_shapes_are_what_they_claim():
    image = np.array(draw("square", "red"))
    assert image.shape == (224, 224, 3)
    assert tuple(image[112, 112]) == COLORS["red"]  # the middle is filled
    assert tuple(image[5, 5]) == (255, 255, 255)  # the corner is background
    assert len(shape_points("star")) == 10
    assert len(shape_points("triangle")) == 3


# --- exported data: the real benchmark -------------------------------------------------


def settings_of(model: dict) -> dict:
    return {(s["dim"], s["precision"]): s for s in model["settings"]}


def test_exported_tradeoff_is_complete_and_consistent():
    data = read_json(LESSON, "tradeoff")
    assert data["task"]["paragraphs"] == 2067
    assert [m["id"] for m in data["models"]] == ["minilm", "mxbai_xsmall", "arctic_m"]
    for model in data["models"]:
        table = settings_of(model)
        full = model["full_dim"]
        assert table[(full, "float32")]["bytes"] == full * 4
        assert table[(full, "binary")]["bytes"] == full / 8
        for setting in model["settings"]:
            assert (
                0
                <= setting["recall_at_1"]
                <= setting["recall_at_5"]
                <= setting["recall_at_10"]
                <= 1
            )
        # The main findings the page states:
        assert table[(full, "float32")]["recall_at_10"] > 0.9
        assert (
            abs(table[(full, "int8")]["recall_at_10"] - table[(full, "float32")]["recall_at_10"])
            < 0.01
        )
        assert table[(full, "binary")]["recall_at_10"] < table[(full, "float32")]["recall_at_10"]
        assert (
            table[(full, "binary_rescored")]["recall_at_10"]
            > table[(full, "binary")]["recall_at_10"]
        )
        assert (
            table[(16, "float32")]["recall_at_10"] < table[(full, "float32")]["recall_at_10"] - 0.2
        )


def test_leaving_out_the_query_prefix_costs_a_lot():
    data = read_json(LESSON, "tradeoff")
    arctic = next(m for m in data["models"] if m["id"] == "arctic_m")
    full = next(s for s in arctic["settings"] if s["dim"] == 768 and s["precision"] == "float32")
    assert arctic["without_query_prompt"]["recall_at_10"] < full["recall_at_10"] - 0.2


def test_exported_examples_match_the_settings():
    data = read_json(LESSON, "tradeoff")
    examples = read_json(LESSON, "examples")
    assert len(examples["questions"]) == 8
    keys = {f"{m['id']}/{s['dim']}/{s['precision']}" for m in data["models"] for s in m["settings"]}
    assert set(examples["ranks"]) == keys
    assert all(0 <= rank <= 10 for ranks in examples["ranks"].values() for rank in ranks)


def test_exported_clip_similarities_find_the_right_shape():
    data = read_json(LESSON, "multimodal")
    similarity = np.array(data["similarity"])
    assert similarity.shape == (len(data["captions"]), len(SHAPES) * len(COLORS))
    assert data["exact_correct"] >= 12  # of 16 captions such as "a red circle"
    for caption, row in zip(data["captions"][:16], similarity):  # the color is always right
        assert data["images"][int(row.argmax())]["color"] == caption.split()[1]
    assert np.allclose(np.array(data["probability"]).sum(axis=1), 1.0, atol=0.01)
    sun = data["captions"].index("the sun")
    best = data["images"][int(similarity[sun].argmax())]
    assert (best["shape"], best["color"]) == ("circle", "yellow")
