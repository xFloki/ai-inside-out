import math

import torch

from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l05_build_a_gpt.model import (
    GPT,
    GPTConfig,
    load_checkpoint,
    save_checkpoint,
)

TINY = GPTConfig(vocab_size=11, block_size=16, n_layer=2, n_head=2, d_model=16, dropout=0.0)


def test_lesson_model_has_the_parameter_count_the_page_states():
    assert GPT(GPTConfig()).n_params() == 826_368


def test_shapes_and_untrained_loss():
    seed_everything(0)
    model = GPT(TINY)
    idx = torch.randint(0, TINY.vocab_size, (3, 16))
    logits, loss = model(idx, idx)
    assert logits.shape == (3, 16, TINY.vocab_size)
    # Before training every token is about equally likely, so the loss is close to ln(vocab_size).
    assert abs(loss.item() - math.log(TINY.vocab_size)) < 0.1


def test_a_position_cannot_see_the_future():
    seed_everything(0)
    model = GPT(TINY).eval()
    idx = torch.randint(0, TINY.vocab_size, (1, 16))
    changed = idx.clone()
    changed[0, 10] = (changed[0, 10] + 1) % TINY.vocab_size
    a, _ = model(idx)
    b, _ = model(changed)
    assert torch.allclose(a[0, :10], b[0, :10], atol=1e-6)  # positions before the change agree
    assert not torch.allclose(a[0, 10:], b[0, 10:], atol=1e-6)  # from the change on, they differ


def test_training_reduces_the_loss():
    seed_everything(0)
    model = GPT(TINY)
    pattern = torch.arange(17).remainder(TINY.vocab_size).unsqueeze(0)  # 0 1 2 ... 10 0 1 ...
    x, y = pattern[:, :-1], pattern[:, 1:]
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-2)
    first = None
    for _ in range(60):
        _, loss = model(x, y)
        first = first if first is not None else loss.item()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    assert loss.item() < 0.5 * first


def test_generate_appends_tokens_and_handles_long_contexts():
    seed_everything(0)
    model = GPT(TINY)
    start = torch.zeros((1, 1), dtype=torch.long)
    out = model.generate(start, 40, generator=torch.Generator().manual_seed(0))
    assert out.shape == (1, 41)  # longer than block_size: the context is cropped, not an error
    assert out.min() >= 0
    assert out.max() < TINY.vocab_size


def test_checkpoint_round_trip(tmp_path):
    seed_everything(0)
    model = GPT(TINY)
    save_checkpoint(model, tmp_path / "ckpt.pt", step=3)
    loaded, checkpoint = load_checkpoint(tmp_path / "ckpt.pt")
    assert checkpoint["step"] == 3
    idx = torch.randint(0, TINY.vocab_size, (1, 8))
    assert torch.equal(model.eval()(idx)[0], loaded(idx)[0])
