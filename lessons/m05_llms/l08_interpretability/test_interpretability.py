"""Tests for m05_llms/l08_interpretability. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l08_interpretability import export
from lessons.m05_llms.l08_interpretability.logit_lens import (
    first_layer_with_answer,
    logit_lens,
    read_lens,
    residual_stream,
)
from lessons.m05_llms.l08_interpretability.patch import patched_probs
from lessons.m05_llms.l08_interpretability.probe import build_sentences, probe_accuracy
from lessons.m05_llms.l08_interpretability.sae import (
    SparseAutoencoder,
    normalize,
    sae_loss,
    sae_report,
    top_examples,
    train_sae,
)


class FakeTokenizer:
    bos_token_id = 0

    def encode(self, text: str) -> list[int]:
        return [1 + (ord(c) % 40) for c in text]

    def decode(self, ids: list[int]) -> str:
        return "".join(f"<{i}>" for i in ids)


@pytest.fixture(scope="module")
def tiny_gpt2():
    """A randomly initialized GPT-2 with 3 small blocks. Same code path as the real one, no download."""
    from transformers import GPT2Config, GPT2LMHeadModel

    seed_everything(0)
    config = GPT2Config(vocab_size=50, n_positions=32, n_embd=16, n_layer=3, n_head=2)
    return GPT2LMHeadModel(config).eval()


def test_stream_has_one_row_per_depth_and_the_last_row_is_the_output(tiny_gpt2):
    ids = [0, 5, 9, 3, 7]
    stream = residual_stream(tiny_gpt2, ids)
    assert stream.shape == (3 + 1, 5, 16)  # embeddings, then after each of 3 blocks
    assert torch.allclose(
        stream[0], tiny_gpt2.transformer.wte.weight[ids] + tiny_gpt2.transformer.wpe.weight[:5]
    )
    probs = logit_lens(tiny_gpt2, stream)
    assert probs.shape == (4, 5, 50)
    assert torch.allclose(probs.sum(dim=-1), torch.ones(4, 5), atol=1e-5)
    # The lens at the last layer is not an approximation: it is the model's real output.
    real = torch.softmax(tiny_gpt2(torch.tensor([ids])).logits[0], dim=-1)
    assert torch.allclose(probs[-1], real, atol=1e-5)


def test_read_lens_by_hand():
    # 3 depths, 1 position, 4 tokens. The final answer is token 2.
    probs = torch.tensor([[[0.6, 0.2, 0.1, 0.1]], [[0.4, 0.1, 0.3, 0.2]], [[0.1, 0.1, 0.6, 0.2]]])
    lens = read_lens(probs, FakeTokenizer(), top_k=2)
    assert lens["answer"] == ["<2>"]
    assert torch.allclose(lens["answer_prob"][:, 0], torch.tensor([0.1, 0.3, 0.6]))
    # Rank = how many tokens are more likely than the answer at that depth.
    assert lens["answer_rank"][:, 0].tolist() == [2, 1, 0]
    assert lens["top_tokens"][0][0] == ["<0>", "<1>"]
    uniform = torch.full((1, 1, 4), 0.25)
    assert read_lens(uniform, FakeTokenizer(), top_k=1)["entropy_bits"].item() == pytest.approx(2.0)


def test_first_layer_with_answer():
    #                  position 0: on top from depth 2;  position 1: on top at depth 1, lost, back at 3
    rank = torch.tensor([[5, 3], [1, 0], [0, 2], [0, 0]])
    assert first_layer_with_answer(rank) == [2, 3]


def test_probe_sentences_are_balanced_and_the_last_word_is_no_clue():
    sentences, labels = build_sentences(400, np.random.default_rng(0))
    assert labels.mean() == 0.5
    assert len(set(sentences)) == 400  # nothing is in both training and test
    last_is_plural = np.array([s.endswith("s") for s in sentences])
    assert last_is_plural.mean() == 0.5
    assert (last_is_plural == labels.astype(bool)).mean() == 0.5  # independent of the label
    assert sentences[0].startswith("The ")


def test_probe_finds_a_linear_signal_and_the_control_does_not():
    rng = np.random.default_rng(0)
    labels = np.tile([0, 1], 150)
    features = rng.normal(size=(300, 2, 24))  # layer 0: pure noise
    features[:, 1, 3] += 3.0 * (2 * labels - 1)  # layer 1: the label is written along one direction
    result = probe_accuracy(features, labels, n_train=200, rng=rng)
    assert result["real"][0] < 0.65
    assert result["real"][1] > 0.95
    assert all(score < 0.65 for score in result["control"])


def test_patching_swaps_only_what_one_block_adds(tiny_gpt2):
    ids, other = [0, 5, 9, 3, 7], [0, 5, 2, 3, 7]
    original = logit_lens(tiny_gpt2, residual_stream(tiny_gpt2, ids))[-1, -1]
    # Patching a sentence with itself changes nothing.
    assert torch.allclose(patched_probs(tiny_gpt2, ids, ids, 2), original, atol=1e-5)
    # Patching the last block from another sentence gives neither run's output.
    mixed = patched_probs(tiny_gpt2, ids, other, 3)
    replaced = logit_lens(tiny_gpt2, residual_stream(tiny_gpt2, other))[-1, -1]
    assert not torch.allclose(mixed, original, atol=1e-5)
    assert not torch.allclose(mixed, replaced, atol=1e-5)


def sparse_data(n: int = 2000, d: int = 16, n_true: int = 40) -> torch.Tensor:
    """Vectors that really are sums of a few directions from a hidden dictionary."""
    generator = torch.Generator().manual_seed(0)
    dictionary = torch.nn.functional.normalize(torch.randn(n_true, d, generator=generator), dim=1)
    active = (torch.rand(n, n_true, generator=generator) < 0.05).float()
    strength = torch.rand(n, n_true, generator=generator) + 0.5
    return (active * strength) @ dictionary


def test_sae_learns_a_sparse_code():
    seed_everything(0)
    x = normalize(sparse_data())
    assert x.pow(2).mean().item() == pytest.approx(1.0, abs=1e-4)
    fresh = SparseAutoencoder(16, 64)
    sae = train_sae(x, n_features=64, steps=400, l1=0.2)
    assert sae_loss(sae, x, 0.2) < 0.5 * sae_loss(fresh, x, 0.2)
    report = sae_report(sae, x)
    assert report["variance_explained"] > 0.7
    assert report["n_features"] == 64
    # A larger sparsity penalty buys fewer active features and pays in reconstruction.
    strict = sae_report(train_sae(x, n_features=64, steps=400, l1=2.0), x)
    assert strict["active_per_token"] < report["active_per_token"]
    assert strict["variance_explained"] < report["variance_explained"]
    feature = int(sae.encode(x).detach().max(dim=0).values.argmax())
    examples = top_examples(sae, x, feature, k=5)
    activations = [a for _, a in examples]
    assert activations == sorted(activations, reverse=True)
    assert activations[0] > 0


def test_export_of_the_lens_is_reproducible(tmp_data_dir, tiny_gpt2):
    def write() -> bytes:
        data = export.build_lens(tiny_gpt2, FakeTokenizer(), [("a", "hello"), ("b", "to be")])
        return export.write_json(export.LESSON, "lens", data, seed=0, digits=3).read_bytes()

    assert write() == write()
    sentence = read_json(export.LESSON, "lens")["sentences"][0]
    assert len(sentence["tokens"]) == 6  # the start token and five characters
    assert np.array(sentence["top_probs"]).shape == (4, 6, 5)


def test_committed_export_shows_what_the_page_claims(monkeypatch):
    monkeypatch.delenv("AIO_DATA_DIR", raising=False)
    lens = read_json(export.LESSON, "lens")
    assert lens["n_layer"] == 12
    george = lens["sentences"][0]
    guesses = [
        layer[-1][0] for layer in george["top_tokens"]
    ]  # top guess after "George", per depth
    assert guesses[0] == " George"  # the embedding of a token mostly predicts itself
    assert guesses[8] == " Bush"
    assert guesses[12] == " Washington" == george["answer"][-1]
    assert george["first_layer"][-1] == 11
    probe = read_json(export.LESSON, "probe")
    assert probe["real"][0] < 0.7
    assert min(probe["real"][3:]) >= 0.98
    assert max(probe["control"]) < 0.6
    patch = read_json(export.LESSON, "patch")
    assert patch["original"] > 0.6
    assert patch["patched"][8] > 0.6  # block 9 hardly matters
    assert patch["patched"][9] < 0.25  # block 10 does
    assert patch["original_other"] < 0.01
    assert patch["patched"][0] < 0.01  # block 1 matters most ...
    assert patch["block_1_at_name"] < 0.01  # ... through what it writes at the name
    assert patch["patched_other"][9] > 0.2  # "Anna" rises instead
    sae = read_json(export.LESSON, "sae")
    assert sae["report"]["variance_explained"] > 0.8
    assert sae["report"]["active_per_token"] < 30
    assert 0.65 < sae["held_out"]["variance_explained"] < 0.75
    assert len(sae["features"]) == export.N_SHOWN_FEATURES
