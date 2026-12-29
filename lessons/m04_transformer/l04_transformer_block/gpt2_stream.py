"""Watch the residual stream of a real model, using the block from this lesson.

GPT-2 small is 12 blocks with exactly the structure of ``Block``. This file
copies GPT-2's weights into 12 of our blocks, runs a sentence through them,
and records what every block adds to the stream. It also reads the stream
after every block as if the model stopped there, to see when the prediction
for the next token forms (a technique known as the logit lens).

The model (about 550 MB) is downloaded from Hugging Face the first time.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

from lessons.m04_transformer.l04_transformer_block.transformer_block import (
    Block,
    LayerNorm,
    block_writes,
)

MODEL_ID = "openai-community/gpt2"
SENTENCES = [
    ("mary", "When Mary and John went to the store, John gave a drink to"),
    ("count", "One, two, three, four,"),
    ("keys", "The keys to the cabinet"),
    ("obama", "Barack Obama was born in the state of"),
]


# region: load
def load_block(state: dict[str, torch.Tensor], layer: int, d_model: int, n_head: int) -> Block:
    """Copy the weights of one GPT-2 layer into a ``Block``."""
    block = Block(d_model, n_head, causal=True)
    prefix = f"transformer.h.{layer}."
    # GPT-2 stores linear layers transposed (it calls them Conv1D), hence the .T
    block.load_state_dict(
        {
            "ln_1.weight": state[prefix + "ln_1.weight"],
            "ln_1.bias": state[prefix + "ln_1.bias"],
            "attn.qkv.weight": state[prefix + "attn.c_attn.weight"].T,
            "attn.qkv.bias": state[prefix + "attn.c_attn.bias"],
            "attn.proj.weight": state[prefix + "attn.c_proj.weight"].T,
            "attn.proj.bias": state[prefix + "attn.c_proj.bias"],
            "ln_2.weight": state[prefix + "ln_2.weight"],
            "ln_2.bias": state[prefix + "ln_2.bias"],
            "mlp.fc.weight": state[prefix + "mlp.c_fc.weight"].T,
            "mlp.fc.bias": state[prefix + "mlp.c_fc.bias"],
            "mlp.proj.weight": state[prefix + "mlp.c_proj.weight"].T,
            "mlp.proj.bias": state[prefix + "mlp.c_proj.bias"],
        }
    )
    return block.eval()


# endregion


class GPT2Stream:
    """GPT-2 small rebuilt from this lesson's ``Block``, with the stream exposed."""

    def __init__(self) -> None:
        from transformers import GPT2LMHeadModel, GPT2TokenizerFast

        self.tokenizer = GPT2TokenizerFast.from_pretrained(MODEL_ID)
        reference = GPT2LMHeadModel.from_pretrained(MODEL_ID).eval()
        self.reference = reference  # kept only so that tests can compare against it
        state = reference.state_dict()
        config = reference.config
        self.wte = state["transformer.wte.weight"]  # (vocab, d_model) token embeddings
        self.wpe = state["transformer.wpe.weight"]  # (1024, d_model) learned positions
        self.blocks = [
            load_block(state, i, config.n_embd, config.n_head) for i in range(config.n_layer)
        ]
        self.ln_f = LayerNorm(config.n_embd)
        self.ln_f.load_state_dict(
            {"weight": state["transformer.ln_f.weight"], "bias": state["transformer.ln_f.bias"]}
        )

    def encode(self, text: str) -> list[int]:
        return [self.tokenizer.bos_token_id, *self.tokenizer.encode(text)]  # start token first

    # region: run
    @torch.no_grad()
    def run(self, ids: list[int]) -> dict:
        """Return the stream before the first block and what every block wrote into it."""
        tokens = torch.tensor(ids)
        x = (self.wte[tokens] + self.wpe[: len(ids)])[None]  # (1, T, d_model)
        stream, attn_writes, mlp_writes = [x[0]], [], []
        for block in self.blocks:
            writes = block_writes(block, x)
            x = writes["out"]
            attn_writes.append(writes["attn"][0])
            mlp_writes.append(writes["mlp"][0])
            stream.append(x[0])
        return {
            "stream": torch.stack(stream),  # (n_layer + 1, T, d_model)
            "attn": torch.stack(attn_writes),  # (n_layer, T, d_model)
            "mlp": torch.stack(mlp_writes),  # (n_layer, T, d_model)
        }

    @torch.no_grad()
    def read(self, x: torch.Tensor) -> torch.Tensor:
        """Turn stream vectors into next-token probabilities, as the end of the model does."""
        logits = self.ln_f(x) @ self.wte.T  # GPT-2 reuses the embedding matrix to read out
        return F.softmax(logits, dim=-1)

    # endregion


@torch.no_grad()
def trace(model: GPT2Stream, text: str, top_k: int = 3) -> dict:
    """Everything the page shows for one sentence."""
    ids = model.encode(text)
    result = model.run(ids)
    stream, attn, mlp = result["stream"], result["attn"], result["mlp"]
    probs = model.read(stream)  # (n_layer + 1, T, vocab)

    final = probs[-1]  # the model's real output
    answer = final.argmax(dim=-1)  # (T,) what the model predicts after each token
    top = probs.topk(top_k, dim=-1)
    decode = model.tokenizer.decode
    return {
        "tokens": [decode([i]) for i in ids],
        # How long the stream vector is at each depth, and how long each write is.
        "stream_norm": stream.norm(dim=-1),  # (n_layer + 1, T)
        "attn_norm": attn.norm(dim=-1),  # (n_layer, T)
        "mlp_norm": mlp.norm(dim=-1),  # (n_layer, T)
        # Does the stream at this depth already point the way the final stream does?
        "cosine_to_final": F.cosine_similarity(
            stream, stream[-1][None], dim=-1
        ),  # (n_layer + 1, T)
        # Reading the stream early: the top guesses and the probability of the final answer.
        "answer": [decode([i]) for i in answer.tolist()],
        "answer_prob": probs.gather(-1, answer.expand(len(probs), -1)[..., None])[..., 0],
        "top_tokens": [
            [[decode([i]) for i in row] for row in layer] for layer in top.indices.tolist()
        ],
        "top_probs": top.values,  # (n_layer + 1, T, top_k)
    }
