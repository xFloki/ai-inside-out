import numpy as np
import pytest
import torch

from lessons.common.export import export_dir
from lessons.common.seeds import make_rng, seed_everything
from lessons.m04_transformer.l05_build_a_gpt.inference import (
    LESSON,
    cross_entropy,
    dequantize,
    early_readout,
    forward,
    generate,
    load_exported,
    quantize,
    softmax,
)
from lessons.m04_transformer.l05_build_a_gpt.model import GPT, GPTConfig

TINY = GPTConfig(vocab_size=11, block_size=16, n_layer=2, n_head=2, d_model=16, dropout=0.0)

needs_exported_weights = pytest.mark.skipif(
    not (export_dir(LESSON) / "model.json").exists(),
    reason="the exported weights are redirected or missing (run the lesson's export.py)",
)


def tiny_model_and_params():
    seed_everything(0)
    model = GPT(TINY).eval()
    # Random weights large enough for attention patterns and logits to be far from uniform.
    with torch.no_grad():
        for parameter in model.parameters():
            parameter.normal_(0.0, 0.3)
    params = {name: tensor.numpy() for name, tensor in model.state_dict().items()}
    return model, params


def test_numpy_forward_matches_pytorch():
    model, params = tiny_model_and_params()
    ids = make_rng(1).integers(0, TINY.vocab_size, size=16)
    expected, _ = model(torch.from_numpy(ids)[None])
    trace = forward(params, ids, TINY.n_head)
    assert trace["logits"].shape == (16, TINY.vocab_size)
    assert np.allclose(trace["logits"], expected[0].detach().numpy(), atol=1e-4)


def test_attention_rows_are_distributions_over_the_past():
    _, params = tiny_model_and_params()
    ids = make_rng(2).integers(0, TINY.vocab_size, size=12)
    trace = forward(params, ids, TINY.n_head)
    assert len(trace["layers"]) == TINY.n_layer
    for layer in trace["layers"]:
        attention = layer["attention"]  # (n_head, T, T)
        assert attention.shape == (TINY.n_head, 12, 12)
        assert np.allclose(attention.sum(axis=-1), 1.0, atol=1e-5)
        assert np.all(np.triu(attention, k=1) == 0.0)  # nothing on the future


def test_early_readout_ends_at_the_real_prediction():
    _, params = tiny_model_and_params()
    ids = make_rng(3).integers(0, TINY.vocab_size, size=10)
    trace = forward(params, ids, TINY.n_head)
    readout = early_readout(params, trace)
    assert readout.shape == (1 + 2 * TINY.n_layer, 10, TINY.vocab_size)
    assert np.allclose(readout[-1], softmax(trace["logits"]), atol=1e-6)


def test_greedy_generation_is_deterministic_and_sampling_is_seeded():
    _, params = tiny_model_and_params()
    greedy = generate(params, [1, 2, 3], 30, TINY.n_head)
    assert greedy == generate(params, [1, 2, 3], 30, TINY.n_head)
    assert len(greedy) == 33  # runs past block_size by cropping the context
    a = generate(params, [1, 2, 3], 10, TINY.n_head, rng=make_rng(5), temperature=0.8)
    b = generate(params, [1, 2, 3], 10, TINY.n_head, rng=make_rng(5), temperature=0.8)
    assert a == b


def test_cross_entropy_of_uniform_logits_is_log_vocab():
    logits = np.zeros((4, 8), dtype=np.float32)
    assert cross_entropy(logits, np.array([0, 3, 5, 7])) == pytest.approx(np.log(8))


def test_quantization_error_is_at_most_half_a_step():
    values = make_rng(0).normal(scale=0.05, size=(64, 32)).astype(np.float32)
    ints, scale = quantize(values)
    assert ints.dtype == np.int8
    assert np.abs(ints).max() == 127
    assert np.abs(dequantize(ints, scale) - values).max() <= scale / 2 + 1e-7


@needs_exported_weights
def test_trained_model_has_learned_english_spelling():
    params, info = load_exported("final")
    vocab = info["vocab"]
    n_head = info["config"]["n_head"]
    ids = np.array([vocab.index(ch) for ch in "First Citizen:\nBefore we proceed any furth"])
    probs = softmax(forward(params, ids, n_head)["logits"][-1])
    assert vocab[int(probs.argmax())] == "e"  # "furth" -> "further"
    assert probs.max() > 0.5


@needs_exported_weights
def test_untrained_checkpoint_is_close_to_uniform():
    params, info = load_exported("step_00000")
    ids = np.array([info["vocab"].index(ch) for ch in "ROMEO:"])
    probs = softmax(forward(params, ids, info["config"]["n_head"])["logits"][-1])
    assert probs.max() < 3 / info["config"]["vocab_size"]


@needs_exported_weights
def test_exported_losses_tell_the_training_story():
    _, info = load_exported("final")
    first, last = info["checkpoints"][0], info["checkpoints"][-1]
    assert abs(first["val_loss"] - np.log(info["config"]["vocab_size"])) < 0.1
    assert last["val_loss"] < 1.75
    # The int8 weights the page runs lose almost nothing against the float32 originals.
    assert abs(last["val_loss_int8"] - last["val_loss"]) < 0.05
