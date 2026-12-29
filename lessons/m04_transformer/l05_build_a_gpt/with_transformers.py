"""The same model built from a library: Hugging Face ``transformers`` already ships this architecture.

``model.py`` is GPT-2 with smaller numbers, so a ``GPT2Config`` with those numbers gives
a network that computes the same function. :func:`to_hf_gpt2` copies our trained weights
into it, and the test checks that both produce the same logits. Nothing is downloaded.

    uv run python -m lessons.m04_transformer.l05_build_a_gpt.with_transformers
"""

from __future__ import annotations

import torch
from transformers import GPT2Config, GPT2LMHeadModel

from lessons.m04_transformer.l05_build_a_gpt.inference import load_exported
from lessons.m04_transformer.l05_build_a_gpt.model import GPT, GPTConfig

TEXT = "First Citizen:\nBefore we proceed any further, hear me speak.\n\nAll:\nSpeak, speak.\n"


# region: hf_config
def hf_config(config: GPTConfig) -> GPT2Config:
    """Our five numbers, under the names GPT-2 uses for them."""
    return GPT2Config(
        vocab_size=config.vocab_size,
        n_positions=config.block_size,
        n_embd=config.d_model,
        n_layer=config.n_layer,
        n_head=config.n_head,
        resid_pdrop=config.dropout,
        embd_pdrop=config.dropout,
        attn_pdrop=config.dropout,
        bos_token_id=None,  # a character model has no special tokens
        eos_token_id=None,
    )


# endregion


def to_hf_gpt2(model: GPT) -> GPT2LMHeadModel:
    """Copy the weights of our GPT into a Hugging Face GPT-2 of the same shape.

    Three differences in how GPT-2 stores the same numbers:

    * its linear layers are ``Conv1D`` modules that keep weights as (in, out), so ours are transposed;
    * query, key and value live side by side in one layer called ``c_attn``;
    * ``lm_head`` shares its matrix with the token embedding. Ours does not, so we untie it.
    """
    hf = GPT2LMHeadModel(hf_config(model.config))
    hf.lm_head.weight = torch.nn.Parameter(model.lm_head.weight.detach().clone())  # untie
    with torch.no_grad():
        hf.transformer.wte.weight.copy_(model.wte.weight)
        hf.transformer.wpe.weight.copy_(model.wpe.weight)
        for ours, theirs in zip(model.blocks, hf.transformer.h):
            qkv = (ours.attn.query, ours.attn.key, ours.attn.value)
            theirs.attn.c_attn.weight.copy_(torch.cat([layer.weight.T for layer in qkv], dim=1))
            theirs.attn.c_attn.bias.copy_(torch.cat([layer.bias for layer in qkv]))
            theirs.attn.c_proj.weight.copy_(ours.attn.proj.weight.T)
            theirs.attn.c_proj.bias.copy_(ours.attn.proj.bias)
            theirs.mlp.c_fc.weight.copy_(ours.mlp.fc.weight.T)
            theirs.mlp.c_fc.bias.copy_(ours.mlp.fc.bias)
            theirs.mlp.c_proj.weight.copy_(ours.mlp.proj.weight.T)
            theirs.mlp.c_proj.bias.copy_(ours.mlp.proj.bias)
            theirs.ln_1.load_state_dict(ours.ln1.state_dict())
            theirs.ln_2.load_state_dict(ours.ln2.state_dict())
        hf.transformer.ln_f.load_state_dict(model.ln_f.state_dict())
    return hf.eval()


def load_trained() -> tuple[GPT, list[str]]:
    """The trained model as a PyTorch module, from the weights the lesson page runs."""
    params, info = load_exported("final")
    model = GPT(GPTConfig(**info["config"]))
    model.load_state_dict({name: torch.from_numpy(array) for name, array in params.items()})
    return model.eval(), info["vocab"]


def main() -> None:
    ours, vocab = load_trained()
    theirs = to_hf_gpt2(ours)
    idx = torch.tensor([[vocab.index(ch) for ch in TEXT]])
    with torch.no_grad():
        difference = (ours(idx)[0] - theirs(idx).logits).abs().max().item()
    tied = GPT2LMHeadModel(hf_config(ours.config))
    print(f"our GPT:           {ours.n_params():,} parameters")
    print(f"GPT2LMHeadModel:   {tied.num_parameters():,} parameters (lm_head shares the embedding)")
    print(f"largest difference between their logits on the same input: {difference:.1e}")


if __name__ == "__main__":
    main()
