"""The logit lens: read a model's next-token guess after every block.

Every block of a transformer adds to the same residual stream, and the end of
the model turns that stream into next-token probabilities with two steps: a
LayerNorm and the unembedding matrix. Nothing stops you from applying those two
steps early. That is the whole technique, and it shows a prediction forming.

The model (GPT-2 small, about 550 MB) is downloaded from Hugging Face the first time.

    uv run python -m lessons.m05_llms.l08_interpretability.logit_lens
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

from lessons.common.seeds import seed_everything

MODEL_ID = "openai-community/gpt2"
SENTENCES = [
    ("george", "The first president of the United States was George"),
    ("days", "Monday, Tuesday, Wednesday,"),
    ("sun", "The sun rises in the east and sets in the"),
    ("mary", "When Mary and John went to the store, John gave a drink to"),
    ("hamlet", "To be or not to"),
    ("wall", "The Great Wall of"),
]


def load_gpt2():
    from transformers import GPT2LMHeadModel, GPT2TokenizerFast

    tokenizer = GPT2TokenizerFast.from_pretrained(MODEL_ID)
    model = GPT2LMHeadModel.from_pretrained(MODEL_ID).eval()
    return model, tokenizer


def encode(tokenizer, text: str) -> list[int]:
    return [tokenizer.bos_token_id, *tokenizer.encode(text)]  # start token first


# region: stream
@torch.no_grad()
def residual_stream(model, ids: list[int]) -> torch.Tensor:
    """The residual stream before the first block and after every block.

    ``(n_layer + 1, time, d_model)``: row 0 is the embeddings, row ``l`` is what the
    stream holds after block ``l`` has added its contribution.
    """
    gpt = model.transformer
    tokens = torch.tensor([ids])
    x = gpt.wte(tokens) + gpt.wpe(torch.arange(len(ids)))  # (1, time, d_model)
    stream = [x[0]]
    for block in gpt.h:
        out = block(x)
        x = out[0] if isinstance(out, tuple) else out
        stream.append(x[0])
    return torch.stack(stream)


# endregion


# region: lens
@torch.no_grad()
def logit_lens(model, stream: torch.Tensor) -> torch.Tensor:
    """Decode every layer of the stream as if it were the last. ``(n_layer + 1, time, vocab)``.

    These are the model's own last two steps, the final LayerNorm and the unembedding,
    applied to a stream they were only trained to read at the very end.
    """
    logits = model.lm_head(model.transformer.ln_f(stream))
    return F.softmax(logits, dim=-1)


# endregion


# region: read
def read_lens(probs: torch.Tensor, tokenizer, top_k: int = 5) -> dict:
    """What the page shows for one sentence, for every layer and position."""
    final = probs[-1]  # (time, vocab): the model's real output
    answer = final.argmax(dim=-1)  # (time,) the token the model ends up predicting
    answer_prob = probs.gather(-1, answer.expand(len(probs), -1)[..., None])[..., 0]
    # Rank 0 means the final answer is already the top guess at this depth.
    answer_rank = (probs > answer_prob[..., None]).sum(dim=-1)
    entropy = -(probs * torch.log2(probs.clamp_min(1e-12))).sum(dim=-1)  # bits
    top = probs.topk(top_k, dim=-1)
    decode = tokenizer.decode
    return {
        "answer": [decode([i]) for i in answer.tolist()],
        "answer_prob": answer_prob,  # (n_layer + 1, time)
        "answer_rank": answer_rank,  # (n_layer + 1, time)
        "entropy_bits": entropy,  # (n_layer + 1, time)
        "top_tokens": [
            [[decode([i]) for i in cell] for cell in layer] for layer in top.indices.tolist()
        ],
        "top_probs": top.values,  # (n_layer + 1, time, top_k)
    }


def first_layer_with_answer(answer_rank: torch.Tensor) -> list[int]:
    """For every position, the first depth from which the final answer stays the top guess."""
    on_top = answer_rank == 0  # (n_layer + 1, time)
    n = len(on_top)
    stays = torch.flip(torch.cumprod(torch.flip(on_top.int(), [0]), dim=0), [0])  # top from here on
    return (n - stays.sum(dim=0)).tolist()


# endregion


def main() -> None:
    seed_everything(0)
    model, tokenizer = load_gpt2()
    for _, text in SENTENCES[:3]:
        ids = encode(tokenizer, text)
        lens = read_lens(logit_lens(model, residual_stream(model, ids)), tokenizer)
        print(f"{text!r}: what comes next, read after every block")
        for layer in range(len(lens["top_tokens"])):
            token, prob = lens["top_tokens"][layer][-1][0], float(lens["top_probs"][layer, -1, 0])
            name = "embeddings" if layer == 0 else f"block {layer:2d}  "
            print(
                f"  {name}  {token!r:14s} {prob:5.0%}   answer rank {int(lens['answer_rank'][layer, -1])}"
            )
        print()


if __name__ == "__main__":
    main()
