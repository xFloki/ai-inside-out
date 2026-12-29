"""Tests for m04_transformer/l03_position. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m04_transformer.l03_position import experiment, export
from lessons.m04_transformer.l03_position.gpt2_positions import cosine_similarity
from lessons.m04_transformer.l03_position.position import (
    add_positions,
    demo_bag_of_tokens,
    frequencies,
    learned_positions,
    rope,
    rope_complex,
    sinusoidal_encoding,
)


def test_frequencies_go_from_one_to_almost_one_over_base():
    freq = frequencies(8)
    assert np.allclose(freq, [1.0, 0.1, 0.01, 0.001])  # 10000^(-2i/8)


def test_sinusoidal_hand_values():
    pe = sinusoidal_encoding(4, 8)
    assert pe.shape == (4, 8)
    assert np.allclose(pe[0], [0, 1, 0, 1, 0, 1, 0, 1])  # position 0: every hand at angle 0
    assert pe[1, 0] == pytest.approx(np.sin(1.0))  # the fastest pair turns 1 radian per position
    assert pe[1, 1] == pytest.approx(np.cos(1.0))
    assert pe[3, 2] == pytest.approx(np.sin(0.3))  # the second pair is 10 times slower


def test_sinusoidal_rows_are_unique_and_have_constant_length():
    pe = sinusoidal_encoding(512, 64)
    assert np.allclose(np.linalg.norm(pe, axis=1), np.sqrt(32))  # sin² + cos² = 1 for each pair
    assert len(np.unique(np.round(pe, 6), axis=0)) == 512


def test_sinusoidal_similarity_depends_only_on_the_offset():
    pe = sinusoidal_encoding(100, 64)
    dots = pe @ pe.T
    assert np.allclose(dots[3, 8], dots[50, 55])
    assert np.allclose(dots[10, 10], 32)
    assert dots[10, 11] > dots[10, 20]  # near positions are more alike than far ones


def test_shifting_a_sinusoidal_position_is_a_rotation():
    # The property the original paper wanted: PE[p + 5] is PE[p] with every clock hand turned
    # by 5 steps of its own frequency, whatever p is. The table stores each hand as (sin, cos);
    # swap the columns to (cos, sin) so that the rotation code can turn it.
    pe = sinusoidal_encoding(50, 8)
    swap = [1, 0, 3, 2, 5, 4, 7, 6]
    turned = rope(pe[:40, swap], np.full(40, 5.0))
    assert np.allclose(turned[:, swap], pe[5:45])


def test_learned_positions_are_a_small_random_table_and_are_added():
    table = learned_positions(16, 8, make_rng(0))
    assert table.shape == (16, 8)
    assert np.abs(table).max() < 0.1
    tokens = np.ones((5, 8))
    assert np.allclose(add_positions(tokens, table), 1 + table[:5])


def test_rope_keeps_lengths_and_leaves_position_zero_alone():
    x = make_rng(1).normal(size=(6, 8))
    positions = np.arange(6)
    rotated = rope(x, positions)
    assert np.allclose(np.linalg.norm(rotated, axis=1), np.linalg.norm(x, axis=1))
    assert np.allclose(rotated[0], x[0])


def test_rope_hand_value():
    # One pair, frequency 1: the point (1, 0) at position p lands on (cos p, sin p).
    rotated = rope(np.array([[1.0, 0.0]]), np.array([2]))
    assert np.allclose(rotated, [[np.cos(2.0), np.sin(2.0)]])


def test_rope_scores_depend_only_on_the_offset():
    rng = make_rng(2)
    q, k = rng.normal(size=(1, 16)), rng.normal(size=(1, 16))

    def score(m: int, n: int) -> float:
        return (rope(q, np.array([m])) @ rope(k, np.array([n])).T).item()

    assert score(3, 1) == pytest.approx(score(10, 8)) == pytest.approx(score(1000, 998))
    assert score(3, 1) != pytest.approx(score(3, 2))


def test_rope_matches_the_complex_number_version():
    x = make_rng(3).normal(size=(10, 12))
    positions = np.arange(10)
    assert np.allclose(rope(x, positions), rope_complex(x, positions))


def test_attention_without_positions_is_a_bag_of_tokens():
    without, with_positions = demo_bag_of_tokens(make_rng(0))
    assert without < 1e-12
    assert with_positions > 1e-3


def test_cosine_similarity():
    sim = cosine_similarity(np.array([[1.0, 0.0], [2.0, 0.0], [0.0, 3.0]]))
    assert np.allclose(sim, [[1, 1, 0], [1, 1, 0], [0, 0, 1]])


def test_experiment_position_information_is_needed():
    # A short run is enough to separate the model without positions from one with them.
    blind = experiment.train("none", steps=150)
    sighted = experiment.train("rope", steps=150)
    assert blind["accuracy"][-1] < 0.4
    assert sighted["accuracy"][-1] > 0.9


def test_the_model_without_positions_is_at_the_ceiling():
    # The page says so: 22% is the best any model can do when it cannot see order.
    ceiling = experiment.best_accuracy_without_order(n_sequences=5_000)
    assert ceiling == pytest.approx(0.223, abs=0.005)
    runs = {r["scheme"]: r["accuracy"][-1] for r in read_json(export.LESSON, "experiment")["runs"]}
    assert runs["none"] == pytest.approx(ceiling, abs=0.015)


def test_export_is_reproducible(tmp_data_dir):
    files = ["sinusoidal.json", "rope.json"]
    export.write_json(export.LESSON, "sinusoidal", export.build_sinusoidal(), seed=0, digits=4)
    export.write_json(export.LESSON, "rope", export.build_rope(), seed=0, digits=4)
    first = [(tmp_data_dir / export.LESSON / f).read_bytes() for f in files]
    export.write_json(export.LESSON, "sinusoidal", export.build_sinusoidal(), seed=0, digits=4)
    export.write_json(export.LESSON, "rope", export.build_rope(), seed=0, digits=4)
    assert [(tmp_data_dir / export.LESSON / f).read_bytes() for f in files] == first

    data = read_json(export.LESSON, "rope")
    scores = np.array(data["scores"])
    assert scores.shape == (32, 32)
    assert np.allclose(scores[5, 3], scores[20, 18], atol=1e-3)  # same offset, same score
    assert np.allclose(np.array(data["pair_scores"]).sum(axis=-1), scores, atol=5e-3)
    # The hand-made key is tuned to "one step back": the score peaks when query - key = 1.
    assert scores[10].argmax() == 9
    assert scores[10, 9] == pytest.approx(4.0, abs=1e-3)


def test_exported_experiment_and_gpt2_similarity():
    # The committed files under web/public/data.
    runs = {r["scheme"]: r["accuracy"][-1] for r in read_json(export.LESSON, "experiment")["runs"]}
    assert runs["none"] < 0.4
    assert min(runs["sinusoidal"], runs["learned"], runs["rope"]) > 0.99

    similarity = read_json(export.LESSON, "similarity")
    learned = np.array(similarity["learned"])
    assert learned.shape == (64, 64)
    # Nobody told GPT-2 that position 20 is next to position 21. It learned it.
    assert learned[20, 21] > 0.95
    assert learned[20, 21] > learned[20, 30] > learned[20, 60]


@pytest.mark.slow
def test_full_experiment_all_schemes_solve_the_task():
    runs = {r["scheme"]: r["accuracy"][-1] for r in experiment.run()}
    assert runs["none"] < 0.4
    assert min(runs["sinusoidal"], runs["learned"], runs["rope"]) > 0.99


@pytest.mark.slow
def test_the_learned_table_is_slow_only_because_it_starts_small():
    # The quiz on the page says so: the same table started 50 times larger beats RoPE.
    def solved_at(**kwargs) -> int:
        run = experiment.train(steps=250, **kwargs)
        return next(s for s, a in zip(run["steps"], run["accuracy"], strict=True) if a > 0.99)

    small = solved_at(scheme="learned")
    large = solved_at(scheme="learned", learned_scale=1.0)
    assert large < solved_at(scheme="rope") < small
