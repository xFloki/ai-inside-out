import torch
from transformers import GPT2LMHeadModel

from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l05_build_a_gpt.model import GPT, GPTConfig
from lessons.m04_transformer.l05_build_a_gpt.with_transformers import hf_config, to_hf_gpt2


def test_our_gpt_computes_the_same_function_as_hugging_face_gpt2():
    seed_everything(0)
    ours = GPT(GPTConfig(vocab_size=23, block_size=32, n_layer=2, n_head=2, d_model=32)).eval()
    with torch.no_grad():
        for parameter in ours.parameters():  # far from the initial values, so every weight matters
            parameter.normal_(0.0, 0.2)
    theirs = to_hf_gpt2(ours)
    idx = torch.randint(0, 23, (2, 32))
    with torch.no_grad():
        assert torch.allclose(ours(idx)[0], theirs(idx).logits, atol=1e-4)


def test_parameter_counts_differ_only_by_the_tied_output_layer():
    config = GPTConfig()
    ours = GPT(config)
    theirs = GPT2LMHeadModel(hf_config(config))  # lm_head tied to the token embedding
    assert ours.n_params() - theirs.num_parameters() == config.vocab_size * config.d_model


def test_parameter_table_on_the_page():
    """The lesson page breaks the 826,368 parameters down; these are the rows of that table."""
    model = GPT(GPTConfig())
    count = lambda module: sum(p.numel() for p in module.parameters())  # noqa: E731
    block = model.blocks[0]
    assert count(model.wte) == 8_320
    assert count(model.wpe) == 16_384
    assert count(block.attn) == 66_048
    assert count(block.mlp) == 131_712
    assert count(block.ln1) + count(block.ln2) == 512
    assert count(block) * 4 == 793_088
    assert count(model.ln_f) == 256
    assert count(model.lm_head) == 8_320
