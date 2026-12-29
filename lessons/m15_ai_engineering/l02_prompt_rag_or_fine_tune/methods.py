"""Three ways to make a model answer for Fernhollow Bikes, built on the same small model.

* **Prompt.** Tell the model who it is and how to answer. It knows nothing about the shop.
* **Whole page.** Paste all thirty facts into every prompt.
* **RAG.** Find the three facts closest to the question and paste only those.
* **Fine-tune.** Train LoRA adapters on the thirty questions with their answers, so the facts
  and the house format end up in the weights. Then the prompt can be short.
* **Fine-tune + RAG.** The fine-tuned model, with the three retrieved facts in the prompt.

Everything here is plain PyTorch on top of a Hugging Face model; LoRA is written out in full,
as in module 5 lesson 3, so you can see that nothing else happens.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence

from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.helpdesk import SHOP, TOPICS, Fact

FORMAT_RULE = (
    'Reply with one JSON object and nothing else, like {"topic": "...", "reply": "..."}. '
    f"The topic is one of: {', '.join(TOPICS)}. The reply is one short sentence."
)
LONG_SYSTEM = f"You are the help desk of {SHOP}, a bike shop in Lake Mirren. {FORMAT_RULE}"
SHORT_SYSTEM = f"You are the help desk of {SHOP}."

METHODS = ("prompt", "whole_page", "rag", "fine_tune", "fine_tune_rag")


def facts_block(facts: Sequence[Fact]) -> str:
    return "Facts from the help page:\n" + "\n".join(f"- {f.text}" for f in facts)


# region: messages
def build_messages(method: str, question: str, context: Sequence[Fact] = ()):
    """The chat a method sends. ``context``: the whole page or retrieved facts."""
    if method == "prompt":
        system = LONG_SYSTEM
    elif method in ("whole_page", "rag"):
        system = f"{LONG_SYSTEM}\n\n{facts_block(context)}"
    elif method == "fine_tune":
        system = SHORT_SYSTEM  # format and facts: in the weights now
    elif method == "fine_tune_rag":
        system = f"{SHORT_SYSTEM}\n\n{facts_block(context)}"
    else:
        raise ValueError(f"unknown method {method!r}")
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": question},
    ]


# endregion


def training_target(fact: Fact) -> str:
    """What the fine-tune learns to write for a fact: the house format, with the help-page text."""
    return json.dumps({"topic": fact.topic, "reply": fact.text})


DECLINE = re.compile(
    r"don't know|do not know|not sure|no information|don't have|do not have|unable|"
    r"can't (?:help|provide|answer)|cannot (?:help|provide|answer)|contact|check (?:with|our)|"
    r"not (?:available|provided|mentioned|listed)|sorry",
)


def parse_reply(text: str) -> dict:
    """Read one reply: is it the house format, which topic, the reply text, does it decline."""
    raw = text.strip()
    valid = False
    topic = None
    reply = raw
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict) and set(obj) == {"topic", "reply"} and obj["topic"] in TOPICS:
            valid = True
            topic = obj["topic"]
            reply = str(obj["reply"])
    except (json.JSONDecodeError, TypeError):
        pass
    return {
        "valid": valid,
        "topic": topic,
        "reply": reply,
        "declines": bool(DECLINE.search(reply.lower())),
    }


# region: retrieve
def retrieve(question_vector, fact_vectors, k: int = 3) -> list[int]:
    """Indexes of the k facts closest to the question, by cosine."""
    import numpy as np

    scores = fact_vectors @ question_vector  # unit rows: this is the cosine
    return [int(i) for i in np.argsort(-scores, kind="stable")[:k]]


# endregion


# region: lora
class LoRALinear:
    """A frozen nn.Linear plus a low-rank change: W x + (alpha / r) B A x."""

    def __init__(self, base, rank: int, alpha: float, generator):
        import torch

        self.base = base
        self.scale = alpha / rank
        a = torch.randn(rank, base.in_features, generator=generator) / rank
        self.A = torch.nn.Parameter(a)
        # B starts at zero, so the wrapped layer starts as no change
        self.B = torch.nn.Parameter(torch.zeros(base.out_features, rank))
        base.weight.requires_grad_(False)

    def __call__(self, x):
        return self.base(x) + self.scale * ((x @ self.A.T) @ self.B.T)


def attach_lora(
    model,
    rank: int = 8,
    alpha: float = 16.0,
    targets=("q_proj", "k_proj", "v_proj", "o_proj"),
    seed: int = 0,
):
    """Freeze the model; add LoRA to the named projections of every layer."""
    import torch

    for p in model.parameters():
        p.requires_grad_(False)
    generator = torch.Generator().manual_seed(seed)
    params = []
    for layer in model.model.layers:
        attention = layer.self_attn
        for name in targets:
            wrapped = LoRALinear(getattr(attention, name), rank, alpha, generator)
            params += [wrapped.A, wrapped.B]
            # set it plainly: it is not an nn.Module, on purpose
            object.__setattr__(attention, name, wrapped)
    return params


# endregion
