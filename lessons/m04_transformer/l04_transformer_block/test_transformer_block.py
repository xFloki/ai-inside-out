"""Tests for m04_transformer/l04_transformer_block. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l04_transformer_block import export
from lessons.m04_transformer.l04_transformer_block.transformer_block import (
    Attention,
    Block,
    CrossBlock,
    LayerNorm,
    block_writes,
    parameter_breakdown,
)

D_MODEL, N_HEAD = 16, 4


def gelu_tanh(x: torch.Tensor) -> torch.Tensor:
    return F.gelu(x, approximate="tanh")


def copy_attention(ours: Attention, theirs: nn.MultiheadAttention) -> None:
    theirs.in_proj_weight.copy_(ours.qkv.weight)
    theirs.in_proj_bias.copy_(ours.qkv.bias)
    theirs.out_proj.weight.copy_(ours.proj.weight)
    theirs.out_proj.bias.copy_(ours.proj.bias)


def copy_linear(ours: nn.Linear, theirs: nn.Linear) -> None:
    theirs.weight.copy_(ours.weight)
    theirs.bias.copy_(ours.bias)


def randomize_norms(module: nn.Module) -> None:
    """Fresh layer norms are the identity gain; make them non-trivial so the test means something."""
    for child in module.modules():
        if isinstance(child, LayerNorm):
            nn.init.normal_(child.weight, mean=1.0, std=0.2)
            nn.init.normal_(child.bias, std=0.2)


def test_layer_norm_hand_value_and_pytorch():
    x = torch.tensor([[1.0, 2.0, 3.0, 6.0]])  # mean 3, variance 3.5
    out = LayerNorm(4, eps=0.0)(x)
    assert torch.allclose(out, (x - 3) / np.sqrt(3.5))
    assert out.mean().abs() < 1e-6

    seed_everything(0)
    y = torch.randn(2, 5, D_MODEL) * 3 + 1
    assert torch.allclose(LayerNorm(D_MODEL)(y), nn.LayerNorm(D_MODEL)(y), atol=1e-6)


def test_block_keeps_the_shape():
    seed_everything(0)
    x = torch.randn(2, 7, D_MODEL)
    assert Block(D_MODEL, N_HEAD)(x).shape == x.shape


def test_block_only_adds_to_the_stream():
    seed_everything(0)
    block = Block(D_MODEL, N_HEAD)
    x = torch.randn(1, 6, D_MODEL)
    writes = block_writes(block, x)
    assert torch.allclose(x + writes["attn"] + writes["mlp"], writes["out"], atol=1e-6)
    assert torch.allclose(writes["out"], block(x), atol=1e-6)

    # Silence both parts and the block passes its input through untouched.
    for layer in (block.attn.proj, block.mlp.proj):
        nn.init.zeros_(layer.weight)
        nn.init.zeros_(layer.bias)
    assert torch.equal(block(x), x)


def test_causal_block_cannot_see_the_future_and_encoder_block_can():
    seed_everything(1)
    x = torch.randn(1, 6, D_MODEL)
    changed = x.clone()
    changed[0, 5] = torch.randn(D_MODEL)  # replace the last token

    decoder = Block(D_MODEL, N_HEAD, causal=True)
    assert torch.allclose(decoder(x)[0, :5], decoder(changed)[0, :5], atol=1e-6)

    encoder = Block(D_MODEL, N_HEAD, causal=False)
    assert not torch.allclose(encoder(x)[0, :5], encoder(changed)[0, :5], atol=1e-3)


@pytest.mark.parametrize("causal", [True, False])
def test_block_matches_pytorch_encoder_layer(causal):
    seed_everything(2)
    ours = Block(D_MODEL, N_HEAD, causal=causal)
    randomize_norms(ours)
    theirs = nn.TransformerEncoderLayer(
        D_MODEL, N_HEAD, 4 * D_MODEL, dropout=0.0, activation=gelu_tanh,
        batch_first=True, norm_first=True,
    )  # fmt: skip
    with torch.no_grad():
        copy_attention(ours.attn, theirs.self_attn)
        copy_linear(ours.mlp.fc, theirs.linear1)
        copy_linear(ours.mlp.proj, theirs.linear2)
        copy_linear(ours.ln_1, theirs.norm1)
        copy_linear(ours.ln_2, theirs.norm2)

    x = torch.randn(2, 6, D_MODEL)
    future = torch.triu(torch.ones(6, 6, dtype=torch.bool), diagonal=1) if causal else None
    assert torch.allclose(ours(x), theirs(x, src_mask=future), atol=1e-5)


def test_cross_block_matches_pytorch_decoder_layer():
    seed_everything(3)
    ours = CrossBlock(D_MODEL, N_HEAD)
    randomize_norms(ours)
    theirs = nn.TransformerDecoderLayer(
        D_MODEL, N_HEAD, 4 * D_MODEL, dropout=0.0, activation=gelu_tanh,
        batch_first=True, norm_first=True,
    )  # fmt: skip
    with torch.no_grad():
        copy_attention(ours.attn, theirs.self_attn)
        copy_attention(ours.cross, theirs.multihead_attn)
        copy_linear(ours.mlp.fc, theirs.linear1)
        copy_linear(ours.mlp.proj, theirs.linear2)
        for mine, torch_norm in (
            (ours.ln_1, theirs.norm1),
            (ours.ln_2, theirs.norm2),
            (ours.ln_3, theirs.norm3),
        ):
            copy_linear(mine, torch_norm)

    x = torch.randn(2, 5, D_MODEL)  # what the decoder has written so far
    memory = torch.randn(2, 9, D_MODEL)  # the encoder's output, a different length
    future = torch.triu(torch.ones(5, 5, dtype=torch.bool), diagonal=1)
    assert torch.allclose(ours(x, memory), theirs(x, memory, tgt_mask=future), atol=1e-5)


def test_parameter_breakdown_matches_the_formulas():
    d = 768
    counts = parameter_breakdown(d, 12)
    assert counts["attention"] == 4 * d * d + 4 * d  # W_Q, W_K, W_V, W_O and their biases
    assert counts["mlp"] == 8 * d * d + 5 * d  # d -> 4d -> d
    assert counts["layer_norms"] == 4 * d
    assert counts["total"] == 7_087_872  # one twelfth of GPT-2 small's 85 M block parameters
    assert counts["mlp"] / counts["total"] == pytest.approx(2 / 3, abs=0.01)


def test_export_block_is_reproducible(tmp_data_dir):
    export.export_block()
    file = tmp_data_dir / export.LESSON / "block.json"
    first = file.read_bytes()
    export.export_block()
    assert file.read_bytes() == first
    assert read_json(export.LESSON, "block")["parameters"]["total"] == 7_087_872


def test_exported_stream():
    data = read_json(export.LESSON, "stream")  # the committed file under web/public/data
    assert data["n_layer"] == 12
    mary = next(s for s in data["sentences"] if s["id"] == "mary")
    n_tokens = len(mary["tokens"])
    assert np.array(mary["stream_norm"]).shape == (13, n_tokens)
    assert np.array(mary["attn_norm"]).shape == np.array(mary["mlp_norm"]).shape == (12, n_tokens)
    assert np.array(mary["top_probs"]).shape == (13, n_tokens, 3)

    last = n_tokens - 1
    answer_prob = np.array(mary["answer_prob"])[:, last]
    assert mary["answer"][last] == " Mary"
    assert answer_prob[9] < 0.01  # after block 9 the stream does not say "Mary" yet
    assert answer_prob[10] > 0.9  # one block later it does
    assert answer_prob[12] == pytest.approx(0.677, abs=0.005)  # the model's real output
    assert np.allclose(np.array(mary["cosine_to_final"])[12], 1.0, atol=1e-3)


@pytest.mark.slow
@pytest.mark.network
def test_our_blocks_with_gpt2_weights_reproduce_gpt2():
    from lessons.m04_transformer.l04_transformer_block.gpt2_stream import GPT2Stream

    model = GPT2Stream()
    ids = model.encode("The keys to the cabinet")
    result = model.run(ids)
    with torch.no_grad():
        reference = model.reference(torch.tensor([ids]))
        logits = model.ln_f(result["stream"][-1]) @ model.wte.T
    assert torch.allclose(logits, reference.logits[0], atol=1e-3)
    stored = read_json(export.LESSON, "stream")["sentences"][2]
    assert stored["tokens"] == [model.tokenizer.decode([i]) for i in ids]


@pytest.mark.slow
@pytest.mark.network
def test_the_last_two_blocks_dilute_the_answer_instead_of_erasing_it():
    """The page explains why " Mary" falls from 99.8% to 68%: the stream grows, so the final
    LayerNorm divides by more. Read with the size it had after block 10, the last stream still
    says " Mary"."""
    from lessons.m04_transformer.l04_transformer_block.gpt2_stream import SENTENCES, GPT2Stream

    model = GPT2Stream()
    stream = model.run(model.encode(SENTENCES[0][1]))["stream"][:, -1]  # (13, d_model) last token
    mary = model.tokenizer.encode(" Mary")[0]
    centered = stream - stream.mean(dim=-1, keepdim=True)
    size = stream.std(dim=-1, unbiased=False)  # (13,) what LayerNorm divides by

    def chance(depth: int, size_from: int) -> float:
        normalized = model.ln_f.weight * centered[depth] / size[size_from] + model.ln_f.bias
        return torch.softmax(normalized @ model.wte.T, dim=-1)[mary].item()

    assert chance(10, 10) == pytest.approx(0.998, abs=0.002)
    assert chance(12, 12) == pytest.approx(0.677, abs=0.005)
    assert chance(12, 10) > 0.99  # what blocks 11 and 12 wrote, without the growth
    assert chance(10, 12) < 0.5  # the growth alone, without what they wrote


@pytest.mark.slow
@pytest.mark.network
def test_attention_brings_the_name_and_the_mlp_takes_back_some_of_its_lead():
    """What the page says about block 10, and about the sentence without its start token."""
    from lessons.m04_transformer.l04_transformer_block.gpt2_stream import SENTENCES, GPT2Stream

    model = GPT2Stream()
    text = SENTENCES[0][1]
    mary, them = (model.tokenizer.encode(word)[0] for word in (" Mary", " them"))
    result = model.run(model.encode(text))
    before, attn, mlp = result["stream"][9, -1], result["attn"][9, -1], result["mlp"][9, -1]

    def chance(x: torch.Tensor) -> float:
        return model.read(x)[mary].item()

    assert chance(before + attn) > 0.99
    assert chance(before + mlp) < 0.01
    # The MLP's own write moves the read-out from " Mary" toward " them".
    toward_mary = model.ln_f.weight * (model.wte[mary] - model.wte[them])
    assert (attn - attn.mean()) @ toward_mary > 0
    assert (mlp - mlp.mean()) @ toward_mary < 0

    no_start = model.run(model.tokenizer.encode(text))["stream"][-1, -1]
    assert chance(no_start) == pytest.approx(0.45, abs=0.01)
