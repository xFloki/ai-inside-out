"""Tests for m10_reinforcement_learning/l03_search_and_self_play. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np

from lessons.common.export import read_json
from lessons.m10_reinforcement_learning.l03_search_and_self_play import export
from lessons.m10_reinforcement_learning.l03_search_and_self_play.search_and_self_play import example


def test_example_matches_a_hand_computed_value():
    # TODO(scaffold): assert something a learner could check by hand.
    assert np.allclose(example(np.array([1.0, -2.0])), [2.0, -4.0])


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "example.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    assert len(read_json(export.LESSON, "example")["x"]) == 8
