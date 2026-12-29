"""The real thing: chat templates, token streams and replies with the `transformers` library.

    uv run python -m lessons.m05_llms.l03_base_to_chat.with_transformers

The first run downloads two small models, `HuggingFaceTB/SmolLM2-135M` (the base model) and
`HuggingFaceTB/SmolLM2-135M-Instruct` (the same model after
instruction tuning and a round of training on preferences), about 270 MB
each, both under the Apache-2.0 license. They run on a CPU in a few seconds.
"""

from __future__ import annotations

from collections.abc import Sequence

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from lessons.common.seeds import seed_everything
from lessons.m05_llms.l03_base_to_chat.base_to_chat import (
    TEMPLATES,
    Message,
    Piece,
    assistant_mask,
    render_pieces,
)

BASE_MODEL = "HuggingFaceTB/SmolLM2-135M"
CHAT_MODEL = "HuggingFaceTB/SmolLM2-135M-Instruct"

# Where each template of `base_to_chat.TEMPLATES` comes from. Only the tokenizers of the last
# three are downloaded (a few MB each), never their weights.
TOKENIZERS = {
    "smollm2": CHAT_MODEL,  # Apache-2.0
    "qwen3": "Qwen/Qwen3-0.6B",  # Apache-2.0
    "phi3": "microsoft/Phi-3-mini-4k-instruct",  # MIT
    "tinyllama": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",  # Apache-2.0
}


# region: apply_chat_template
def apply_template(model_id: str, messages: Sequence[Message], add_generation_prompt=True) -> str:
    """The library version of `render`: the tokenizer carries its model's template with it."""
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    return tokenizer.apply_chat_template(
        list(messages), tokenize=False, add_generation_prompt=add_generation_prompt
    )


# endregion


def tokenize_pieces(tokenizer, pieces: Sequence[Piece]) -> list[dict]:
    """Tokenize a rendered conversation and say, for every token, which piece it came from.

    Each token is a dict with its ``id``, its ``text`` (the characters of the string it covers,
    so the texts of all tokens join back into the string), whether it is a ``special`` token,
    and the ``message``, ``role`` and ``part`` of the piece in which it starts.
    """
    text = "".join(piece.text for piece in pieces)
    encoded = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)
    starts = [start for start, _ in encoded["offset_mapping"]]
    starts[0] = 0
    bounds = [*starts, len(text)]  # token i covers text[bounds[i] : bounds[i + 1]]

    piece_ends, position = [], 0
    for piece in pieces:
        position += len(piece.text)
        piece_ends.append(position)

    special_ids = set(tokenizer.all_special_ids) | set(tokenizer.get_added_vocab().values())
    tokens, p = [], 0
    for i, token_id in enumerate(encoded["input_ids"]):
        anchor = encoded["offset_mapping"][i][0]  # the first character the token itself covers
        while anchor >= piece_ends[p]:
            p += 1
        tokens.append(
            {
                "id": token_id,
                "text": text[bounds[i] : bounds[i + 1]],
                "special": token_id in special_ids,
                "message": pieces[p].message,
                "role": pieces[p].role,
                "part": pieces[p].part,
            }
        )
    return tokens


# region: generate
@torch.no_grad()
def generate_reply(model, tokenizer, prompt_ids: Sequence[int], max_new_tokens: int = 40):
    """Greedy decoding, one token at a time, until the model itself ends the turn.

    Returns one dict per generated token: its ``id``, its ``text``, and the ``top`` five
    candidates with their probabilities. The loop is all a chat application does: append the
    most likely token and ask again, and stop when that token is the end-of-turn marker.
    """
    ids = list(prompt_ids)
    steps = []
    for _ in range(max_new_tokens):
        logits = model(torch.tensor([ids])).logits[0, -1]  # (vocab_size,)
        probs = torch.softmax(logits, dim=-1)
        top = torch.topk(probs, 5)
        next_id = int(top.indices[0])  # greedy: take the most likely token
        steps.append(
            {
                "id": next_id,
                "text": tokenizer.decode([next_id]),
                "top": [
                    {"id": int(i), "text": tokenizer.decode([int(i)]), "p": float(p)}
                    for p, i in zip(top.values, top.indices)
                ],
            }
        )
        ids.append(next_id)
        if next_id == tokenizer.eos_token_id:  # <|im_end|>: the turn is over
            break
    return steps


# endregion


def load(model_id: str):
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    # float32 on purpose: the checkpoint is stored in 16 bits, too coarse to read probabilities.
    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.float32).eval()
    return model, tokenizer


def continue_text(model, tokenizer, text: str, max_new_tokens: int = 40) -> str:
    """Give the model raw text, with no template, and return what it appends (greedy)."""
    prompt_ids = tokenizer(text, add_special_tokens=False)["input_ids"]
    steps = generate_reply(model, tokenizer, prompt_ids, max_new_tokens)
    return "".join(step["text"] for step in steps)


def chat(model, tokenizer, messages: Sequence[Message], max_new_tokens: int = 40) -> list[dict]:
    """Render the conversation with the model's own template and generate the assistant's turn."""
    prompt = tokenizer.apply_chat_template(
        list(messages), tokenize=False, add_generation_prompt=True
    )
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    return generate_reply(model, tokenizer, prompt_ids, max_new_tokens)


def reply_text(steps: Sequence[dict], tokenizer) -> str:
    """The text of a generated turn, without its end-of-turn token."""
    return "".join(step["text"] for step in steps if step["id"] != tokenizer.eos_token_id)


def main() -> None:
    seed_everything(0)
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is the capital of France?"},
    ]
    chat_model, chat_tokenizer = load(CHAT_MODEL)

    print("apply_chat_template gives the same string as the from-scratch renderer:")
    rendered = apply_template(CHAT_MODEL, messages)
    print(" ", repr(rendered))
    by_hand = "".join(piece.text for piece in render_pieces(messages, TEMPLATES["smollm2"]))
    print("  equal:", rendered == by_hand)

    print("\nThe token stream the model reads:")
    tokens = tokenize_pieces(chat_tokenizer, render_pieces(messages, TEMPLATES["smollm2"]))
    for token in tokens:
        flag = "special" if token["special"] else ""
        print(
            f"  {token['id']:>6}  {token['text']!r:<14} {token['role']:<10} {token['part']:<8} {flag}"
        )

    print("\nThe reply, token by token (greedy):")
    steps = chat(chat_model, chat_tokenizer, messages)
    for step in steps:
        print(f"  {step['id']:>6}  {step['text']!r:<14} p = {step['top'][0]['p']:.2f}")

    full = [*messages, {"role": "assistant", "content": reply_text(steps, chat_tokenizer)}]
    tokens = tokenize_pieces(chat_tokenizer, render_pieces(full, TEMPLATES["smollm2"], False))
    graded = assistant_mask([t["role"] for t in tokens], [t["part"] for t in tokens])
    print(f"\nInstruction tuning would grade {sum(graded)} of these {len(tokens)} tokens.")

    base_model, base_tokenizer = load(BASE_MODEL)
    question = messages[-1]["content"]
    print("\nThe same question as raw text, no template:")
    print("  base model continues:", repr(continue_text(base_model, base_tokenizer, question)))
    print("  chat model continues:", repr(continue_text(chat_model, chat_tokenizer, question)))


if __name__ == "__main__":
    main()
