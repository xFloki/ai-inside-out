"""Quantize a real model and measure how far its output drifts.

GPT-2 small has 124 million parameters, almost all of them in 2-D weight
matrices. This file quantizes every one of those matrices with the functions
from ``quantize.py``, puts the restored weights back into the model, and
compares what the model says with what it said before.

The model (about 550 MB) is downloaded from Hugging Face the first time.

    uv run python -m lessons.m05_llms.l06_efficient_inference.gpt2_drift
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.seeds import seed_everything
from lessons.m05_llms.l06_efficient_inference.quantize import bits_per_weight, round_trip

MODEL_ID = "openai-community/gpt2"
BITS = [16, 8, 6, 5, 4, 3, 2]
SCHEMES = ["tensor", "row", "block", "mixed"]
EMBEDDING_BITS = 8  # what the "mixed" scheme keeps for the two embedding tables

PROMPTS = [  # GPT-2 small answers the first one wrongly; that is the real model
    ("paris", "The Eiffel Tower is located in the city of"),
    ("story", "Once upon a time, there was a"),
    ("hot", "The opposite of hot is"),
    ("count", "One, two, three, four,"),
]

# A plain paragraph written for this lesson, used to measure perplexity and drift.
EVAL_TEXT = (
    "A bicycle stays upright because the rider keeps steering it back under their own weight. "
    "When the bike starts to lean to the left, a small turn of the handlebars to the left moves "
    "the wheels back under the center of mass, and the lean stops. Most riders never notice "
    "that they do this. They learned it as children, after a few afternoons of falling over, "
    "and the skill has been automatic ever since. Speed helps as well. A fast bicycle needs "
    "only tiny corrections, while a slow one needs large ones, which is why it is so hard to "
    "ride at walking pace. The gears let the rider trade force for distance. In a low gear "
    "the pedals turn easily but the bike moves only a short way with each turn, which is what "
    "you want on a steep hill. In a high gear every turn of the pedals carries the bike a "
    "long way, but it takes much more force to push them around. The chain carries the power "
    "from the front rings to the back wheel, and it loses very little on the way. A clean, "
    "oiled chain passes on more than ninety five percent of the work that the rider puts in. "
    "That makes the bicycle one of the most efficient machines people have ever built. A "
    "person on a bicycle uses less energy to travel a mile than a person on foot, a horse, "
    "a car or a train. The brakes turn all of that motion back into heat. On a long descent "
    "the rims of the wheels can become too hot to touch."
)


def is_matrix(name: str, tensor: torch.Tensor) -> bool:
    """The tensors we quantize: 2-D weights. Biases and LayerNorm stay in float32."""
    return tensor.ndim == 2 and not name.endswith(".attn.bias") and name != "lm_head.weight"


def is_embedding(name: str) -> bool:
    return name.endswith(("wte.weight", "wpe.weight"))


def as_rows(name: str, tensor: torch.Tensor) -> np.ndarray:
    """A weight matrix with one output neuron per row.

    GPT-2 stores its linear layers transposed (it calls them Conv1D), so those are flipped.
    Embedding tables already have one token, or one position, per row.
    """
    w = tensor.numpy()
    return w if is_embedding(name) else w.T


# region: quantize_model
def quantize_state(
    state: dict[str, torch.Tensor], bits: int, scheme: str
) -> tuple[dict[str, torch.Tensor], float]:
    """Quantize every weight matrix of the model. Returns the new weights and the size in MB.

    The schemes are those of ``round_trip``, plus ``mixed``: blocks of 32, but the two
    embedding tables never go below 8 bits. Real formats mix precisions in the same way.
    """
    new_state, total_bits = {}, 0.0
    for name, tensor in state.items():
        if not is_matrix(name, tensor):
            new_state[name] = tensor
            if name != "lm_head.weight" and not name.endswith(".attn.bias"):
                total_bits += 32 * tensor.numel()  # biases and LayerNorm, left alone
            continue
        w = as_rows(name, tensor)  # (rows, columns)
        how, n_bits = scheme, bits
        if scheme == "mixed":
            how = "block"
            if is_embedding(name):
                n_bits = max(bits, EMBEDDING_BITS)
        restored = round_trip(w, n_bits, how)
        restored = restored if is_embedding(name) else restored.T  # back to GPT-2's layout
        new_state[name] = torch.from_numpy(np.ascontiguousarray(restored))
        total_bits += bits_per_weight(w.shape, n_bits, how) * w.size
    new_state["lm_head.weight"] = new_state["transformer.wte.weight"]  # GPT-2 shares these
    return new_state, total_bits / 8 / 1e6


# endregion


# region: measure
@torch.no_grad()
def log_probs(model: torch.nn.Module, ids: list[int]) -> torch.Tensor:
    """Log-probabilities of the next token at every position. ``(time, vocab)``."""
    logits = model(torch.tensor([ids])).logits[0]
    return F.log_softmax(logits.double(), dim=-1)


def perplexity(logp: torch.Tensor, ids: list[int]) -> float:
    """exp of the average loss on the text: about how many tokens the model hesitates between."""
    targets = torch.tensor(ids[1:])
    return float(torch.exp(-logp[:-1].gather(1, targets[:, None]).mean()))


def kl_divergence(logp_original: torch.Tensor, logp_quantized: torch.Tensor) -> float:
    """Average KL divergence from the original predictions to the quantized ones, in bits."""
    kl = (logp_original.exp() * (logp_original - logp_quantized)).sum(dim=-1)  # (time,)
    return float(kl.mean() / np.log(2))


# endregion


class Gpt2Lab:
    """GPT-2 small with its original weights kept aside, so it can be quantized again and again."""

    def __init__(self) -> None:
        from transformers import GPT2LMHeadModel, GPT2TokenizerFast

        self.tokenizer = GPT2TokenizerFast.from_pretrained(MODEL_ID)
        self.model = GPT2LMHeadModel.from_pretrained(MODEL_ID).eval()
        self.original = {k: v.clone() for k, v in self.model.state_dict().items()}
        self.eval_ids = [self.tokenizer.bos_token_id, *self.tokenizer.encode(EVAL_TEXT)]
        self.size_mb = (
            sum(
                32 * v.numel()
                for k, v in self.original.items()
                if k != "lm_head.weight" and not k.endswith(".attn.bias")
            )
            / 8
            / 1e6
        )
        self.reference = log_probs(self.model, self.eval_ids)

    def encode(self, text: str) -> list[int]:
        return [self.tokenizer.bos_token_id, *self.tokenizer.encode(text)]

    def load(self, bits: int | None, scheme: str = "tensor") -> float:
        """Put quantized weights in the model (``bits=None`` restores the original). Size in MB."""
        if bits is None:
            self.model.load_state_dict(self.original)
            return self.size_mb
        state, size_mb = quantize_state(self.original, bits, scheme)
        self.model.load_state_dict(state)
        return size_mb

    def loud_columns(self, k: int = 3) -> torch.Tensor:
        """The ``k`` dimensions in which the vector that scores tokens is by far the largest."""
        self.load(None)
        hidden = self.model.transformer(torch.tensor([self.eval_ids])).last_hidden_state[0]
        return hidden.pow(2).mean(dim=0).topk(k).indices  # (time, d_model) -> (k,)

    @torch.no_grad()
    def blame(self, bits: int = 4, scheme: str = "block") -> dict[str, float]:
        """Perplexity when only one part of the model is quantized: which part does the harm?

        GPT-2 uses one token table twice: to read tokens in and to score every next token.
        Here the two uses are separated, so each can be rounded on its own.
        """
        table, positions = "transformer.wte.weight", "transformer.wpe.weight"
        rounded, _ = quantize_state(self.original, bits, scheme)
        loud = self.loud_columns()
        only_loud = self.original[table].clone()
        only_loud[:, loud] = rounded[table][:, loud]
        all_but_loud = rounded[table].clone()
        all_but_loud[:, loud] = self.original[table][:, loud]
        # The part of the rounding error that all tokens share adds the same to every score.
        shared_error = (rounded[table] - self.original[table]).mean(dim=0)  # (d_model,)
        parts = {
            "read_tokens": {table: rounded[table]},
            "positions": {positions: rounded[positions]},
            "all_but_tables": {k: v for k, v in rounded.items() if not is_embedding(k)}
            | {"lm_head.weight": self.original[table]},
            "score_tokens": {"lm_head.weight": rounded[table]},
            "score_loud_columns": {"lm_head.weight": only_loud},
            "score_other_columns": {"lm_head.weight": all_but_loud},
            "score_shared_error": {"lm_head.weight": self.original[table] + shared_error},
        }
        head = self.model.lm_head
        shared = head.weight
        head.weight = torch.nn.Parameter(shared.detach().clone())  # untie the two uses
        result = {}
        for part, changed in parts.items():
            self.model.load_state_dict(self.original | changed)
            result[part] = perplexity(log_probs(self.model, self.eval_ids), self.eval_ids)
        head.weight = shared  # tie them again
        self.load(None)
        return result

    @torch.no_grad()
    def continue_text(self, text: str, n_tokens: int = 12) -> str:
        """Greedy continuation: always the most likely token."""
        ids = self.encode(text)
        out = self.model.generate(
            torch.tensor([ids]),
            max_new_tokens=n_tokens,
            do_sample=False,
            pad_token_id=self.tokenizer.eos_token_id,
        )
        return self.tokenizer.decode(out[0, len(ids) :])

    def measure(self) -> dict:
        """Perplexity on the evaluation text and drift from the original model."""
        logp = log_probs(self.model, self.eval_ids)
        agree = (logp.argmax(-1) == self.reference.argmax(-1)).float().mean()
        return {
            "perplexity": perplexity(logp, self.eval_ids),
            "kl_bits": kl_divergence(self.reference, logp),
            "top1_agreement": float(agree),
        }


def main() -> None:
    seed_everything(0)
    lab = Gpt2Lab()
    prompt = PROMPTS[0][1]
    print(f"GPT-2 small, {len(lab.eval_ids)} evaluation tokens. Prompt: {prompt!r}\n")
    print("bits  scheme   size MB  perplexity  drift (bits)  same top token  continuation")
    row = lab.measure()
    print(
        f"  32  float    {lab.size_mb:7.1f}  {row['perplexity']:10.1f}  {row['kl_bits']:12.4f}"
        f"  {row['top1_agreement']:14.1%}  {lab.continue_text(prompt)!r}"
    )
    for bits in (8, 4, 2):
        for scheme in SCHEMES:
            size_mb = lab.load(bits, scheme)
            row = lab.measure()
            print(
                f"{bits:4d}  {scheme:6s}   {size_mb:7.1f}  {row['perplexity']:10.1f}"
                f"  {row['kl_bits']:12.4f}  {row['top1_agreement']:14.1%}"
                f"  {lab.continue_text(prompt)!r}"
            )
    print("\nPerplexity when only one part is rounded to 4 bits, in blocks of 32:")
    for part, value in lab.blame().items():
        print(f"  {part:20s} {value:8.1f}")


if __name__ == "__main__":
    main()
