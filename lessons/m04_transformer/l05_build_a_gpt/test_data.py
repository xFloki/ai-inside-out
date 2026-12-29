import numpy as np

from lessons.common.seeds import make_rng
from lessons.m04_transformer.l05_build_a_gpt.data import CharTokenizer, get_batch
from lessons.m04_transformer.l05_build_a_gpt.gap import hold_back_blocks

TEXT = "to be, or not to be: that is the question."


def test_tokenizer_round_trip():
    tokenizer = CharTokenizer(TEXT)
    assert tokenizer.vocab_size == len(set(TEXT))
    assert tokenizer.decode(tokenizer.encode("to be")) == "to be"
    assert tokenizer.chars == sorted(tokenizer.chars)  # ids follow sorted character order


def test_batch_targets_are_inputs_shifted_by_one():
    tokenizer = CharTokenizer(TEXT)
    ids = np.array(tokenizer.encode(TEXT))
    x, y = get_batch(ids, block_size=8, batch_size=4, rng=make_rng(0))
    assert x.shape == y.shape == (4, 8)
    assert (x[:, 1:] == y[:, :-1]).all()
    # Every window really comes from the text.
    for row_x, row_y in zip(x, y):
        window = tokenizer.decode(row_x) + tokenizer.decode(row_y[-1:])
        assert window in TEXT


def test_batches_are_reproducible():
    ids = np.arange(200)
    a, _ = get_batch(ids, 8, 4, make_rng(7))
    b, _ = get_batch(ids, 8, 4, make_rng(7))
    assert (a == b).all()


def test_every_tenth_block_is_held_back():
    trained, held = hold_back_blocks(np.arange(40), block=2, every=10)
    np.testing.assert_array_equal(held, [18, 19, 38, 39])
    assert len(trained) == 36
    assert not set(trained) & set(held)
