"""Record what a real model attends to: the attention weights of GPT-2 small.

GPT-2 small has 12 layers with 12 attention heads each, so one sentence of T
tokens produces 144 tables of T x T weights. This file runs the model on a few
sentences and returns those tables, which the lesson page lets you explore.

The model (about 550 MB) is downloaded from Hugging Face the first time.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

MODEL_ID = "openai-community/gpt2"
START = "<|endoftext|>"  # GPT-2's only special token; we put it first, as its training data did


@dataclass(frozen=True)
class Sentence:
    """A sentence to trace, and why it is in the lesson."""

    id: str
    text: str
    note: str


@dataclass(frozen=True)
class Preset:
    """A head worth looking at: which sentence, which token asks, and where it looks."""

    id: str
    sentence: str
    layer: int
    head: int
    source: str  # the token that asks; the last occurrence in the sentence is used
    target: str  # the token it looks at; the first occurrence in the sentence is used
    title: str
    note: str


SENTENCES = [
    Sentence(
        "animal",
        "The animal didn't cross the street because it was too tired",
        "What does “it” refer to?",
    ),
    Sentence(
        "mary",
        "When Mary and John went to the store, John gave a drink to",
        "Who gets the drink? The model has to find the name that was not repeated.",
    ),
    Sentence(
        "keys",
        "The keys to the cabinet are on the table",
        "The verb “are” has to agree with “keys”, not with the nearer “cabinet”.",
    ),
    Sentence(
        "chef",
        "The chef who trained in Paris opened her own restaurant",
        "“her” points back across a whole clause.",
    ),
    Sentence(
        "dursley",
        "Mr Dursley was proud. Mr Dursley",
        "A rare name, split into three tokens, appears twice.",
    ),
]

PRESETS = [
    Preset(
        "pronoun",
        "animal",
        4,
        3,
        " it",
        " animal",
        "A pronoun finds its noun",
        "From “it”, this head puts almost all of its weight on “animal”.",
    ),
    Preset(
        "previous",
        "animal",
        4,
        11,
        " street",
        " the",
        "One step back",
        "This head ignores meaning: every token looks at the token just before it.",
    ),
    Preset(
        "name",
        "mary",
        9,
        9,
        " to",
        " Mary",
        "Who gets the drink?",
        "From the final “to”, this head looks back at “Mary”, the name the sentence has not repeated.",
    ),
    Preset(
        "subject",
        "keys",
        4,
        3,
        " are",
        " keys",
        "A verb finds its subject",
        "The same head as the first example. From “are” it skips “cabinet” and lands on “keys”.",
    ),
    Preset(
        "copy",
        "dursley",
        5,
        5,
        "urs",
        "ley",
        "What came next last time?",
        "On the second “urs”, this head looks at “ley”: the token that followed “urs” the first time.",
    ),
    Preset(
        "parked",
        "animal",
        5,
        5,
        " tired",
        START,
        "Nothing to find",
        "The same head as the previous example, on a sentence with no repetition. It parks its weight on the start token.",
    ),
]


def load_gpt2():
    """Return (model, tokenizer) for GPT-2 small, in evaluation mode."""
    from transformers import GPT2LMHeadModel, GPT2TokenizerFast

    tokenizer = GPT2TokenizerFast.from_pretrained(MODEL_ID)
    # "eager" makes the model compute attention the long way, so it can return the weights.
    model = GPT2LMHeadModel.from_pretrained(MODEL_ID, attn_implementation="eager")
    return model.eval(), tokenizer


# region: trace
def trace(model, tokenizer, text: str) -> dict:
    """Run GPT-2 on ``text`` and return its tokens, attention and next-token guesses.

    The returned attention has shape (n_layer, n_head, T, T): for every head,
    row i holds the weights token i puts on tokens 0..i (and zeros after i,
    because GPT-2 cannot look ahead).
    """
    import torch

    ids = [tokenizer.bos_token_id, *tokenizer.encode(text)]
    with torch.no_grad():
        out = model(torch.tensor([ids]), output_attentions=True)
    attention = torch.stack(out.attentions)[:, 0].numpy()  # (n_layer, n_head, T, T)
    probs = torch.softmax(out.logits[0, -1], dim=-1)  # (vocab,) guess for the next token
    top = torch.topk(probs, 5)
    return {
        "tokens": [tokenizer.decode([i]) for i in ids],
        "attention": attention,
        "next": [
            {"token": tokenizer.decode([i]), "prob": p}
            for i, p in zip(top.indices.tolist(), top.values.tolist())
        ],
    }


# endregion


def find_pair(tokens: list[str], source: str, target: str) -> tuple[int, int]:
    """Positions of the last ``source`` token and the first ``target`` token."""
    source_index = len(tokens) - 1 - tokens[::-1].index(source)
    target_index = tokens.index(target)
    return source_index, target_index


def quantize(attention: np.ndarray) -> np.ndarray:
    """Store weights in one byte each (steps of 1/255), which is plenty for a picture."""
    return np.round(attention * 255).astype(np.uint8)
