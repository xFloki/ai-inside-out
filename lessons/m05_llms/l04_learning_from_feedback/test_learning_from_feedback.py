"""Tests for m05_llms/l04_learning_from_feedback. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np

from lessons.common.export import read_json
from lessons.m05_llms.l04_learning_from_feedback import export
from lessons.m05_llms.l04_learning_from_feedback.learning_from_feedback import example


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
