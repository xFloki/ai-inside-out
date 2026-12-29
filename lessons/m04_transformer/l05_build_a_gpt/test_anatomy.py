import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.m04_transformer.l05_build_a_gpt.anatomy import (
    attention_by_offset,
    attention_to,
    measure,
    readout_scores,
    report,
    stop_labels,
    switch_off,
)
from lessons.m04_transformer.l05_build_a_gpt.export import LESSON
from lessons.m04_transformer.l05_build_a_gpt.inference import forward, load_exported

# A passage the model never trained on (it is not Shakespeare), so the tests need no download.
PASSAGE = (
    "FIRST WATCHMAN:\nWho goes there? Speak, if thou be a friend to this house.\n\n"
    "SECOND WATCHMAN:\nA friend, and one that brings good news from the king.\n\n"
    "FIRST WATCHMAN:\nThen come thou in, and tell it to my lord before the night is done.\n\n"
    "SECOND WATCHMAN:\nI will, sir, and with all my heart; for he hath waited long.\n"
)


def encode(vocab: list[str], text: str) -> np.ndarray:
    return np.array([vocab.index(ch) for ch in text])


def previous_character_head(T: int) -> np.ndarray:
    """One head that puts all its attention on the character just before (itself at position 0)."""
    attention = np.zeros((1, T, T))
    attention[0, 0, 0] = 1.0
    for t in range(1, T):
        attention[0, t, t - 1] = 1.0
    return attention


def test_a_previous_character_head_has_all_its_weight_at_offset_one():
    by_offset = attention_by_offset(previous_character_head(12), max_offset=3)
    assert by_offset.shape == (1, 4)
    np.testing.assert_allclose(by_offset[0], [0.0, 1.0, 0.0, 0.0])


def test_attention_to_counts_the_weight_on_marked_positions():
    attention = previous_character_head(8)
    is_target = np.array([False, True, False, True, False, False, False, False])
    # Rows 4..7 look at positions 3, 4, 5, 6: one of the four is marked.
    np.testing.assert_allclose(attention_to(attention, is_target, first=4), [0.25])


def test_stop_labels_follow_the_residual_stream():
    assert stop_labels(2) == [
        "embedding",
        "block 1 attention",
        "block 1 MLP",
        "block 2 attention",
        "block 2 MLP",
    ]


def test_the_last_stop_is_the_model_itself():
    params, info = load_exported("final")
    ids = encode(info["vocab"], PASSAGE)
    window, targets = ids[:64], ids[1:65]
    trace = forward(params, window, info["config"]["n_head"])
    loss, accuracy = readout_scores(params, trace, targets)

    probs = np.exp(trace["logits"] - trace["logits"].max(axis=-1, keepdims=True))
    probs /= probs.sum(axis=-1, keepdims=True)
    expected = -np.log(probs[np.arange(64), targets]).mean()
    assert loss[-1] == pytest.approx(expected, abs=1e-5)
    assert accuracy.shape == (1 + 2 * info["config"]["n_layer"],)
    assert loss[-1] < loss[0]


def test_the_trained_model_has_a_previous_character_head_and_a_line_break_head():
    """The claims the lesson page makes about the trained model, checked on the exported data."""
    anatomy = read_json(LESSON, "anatomy")
    heads = {(h["layer"], h["head"]): h for h in anatomy["heads"]}
    assert heads[(1, 3)]["by_offset"][1] > 0.95  # layer 1, head 3: the character before
    assert heads[(1, 4)]["by_offset"][2] > 0.95  # layer 1, head 4: two characters back
    assert (
        heads[(2, 4)]["to_newline"] > 10 * anatomy["newline_rate"]
    )  # layer 2, head 4: line breaks
    accuracies = [stop["accuracy"] for stop in anatomy["stops"]]
    assert accuracies[0] < 0.15
    assert accuracies[-1] > 0.5


def test_a_part_that_is_switched_off_writes_the_same_vector_everywhere():
    params, info = load_exported("final")
    window = encode(info["vocab"], PASSAGE)[:32]
    average = np.linspace(-1, 1, info["config"]["d_model"])
    trace = forward(switch_off(params, 0, "attn", average), window, info["config"]["n_head"])
    written = trace["layers"][0]["after_attn"] - trace["embedding"]
    np.testing.assert_allclose(written, np.tile(average, (32, 1)), atol=1e-5)


def test_the_model_needs_the_attention_of_block_1():
    """The early guess gains only 3 points there, and still the model loses most without it."""
    anatomy = read_json(LESSON, "anatomy")
    stops = {stop["label"]: stop["accuracy"] for stop in anatomy["stops"]}
    without = {part["label"]: part["accuracy"] for part in anatomy["without"]}
    assert stops["block 1 attention"] - stops["embedding"] < 0.04
    assert without["block 1 attention"] < 0.3 < 0.5 < stops["block 4 MLP"]
    assert all(without[f"block {i} attention"] > 0.5 for i in (2, 3, 4))


def test_measure_finds_the_same_heads_on_another_text():
    params, info = load_exported("final")
    vocab = info["vocab"]
    result = measure(
        params, encode(vocab, PASSAGE), info["config"]["n_head"], vocab.index("\n"), windows=2
    )
    heads = {(h["layer"], h["head"]): h for h in result["heads"]}
    assert len(heads) == info["config"]["n_layer"] * info["config"]["n_head"]
    assert heads[(1, 3)]["by_offset"][1] > 0.95
    assert heads[(2, 4)]["to_newline"] > 0.3
    for head in result["heads"]:
        assert 0.0 <= float(np.sum(head["by_offset"])) <= 1.0 + 1e-6


def test_the_readme_shows_the_real_output():
    """The block in README.md is what ``anatomy.py`` prints for the exported measurements."""
    from pathlib import Path

    readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
    assert report(read_json(LESSON, "anatomy")) in readme, (
        "README.md no longer matches the output of anatomy.py: paste it again"
    )
