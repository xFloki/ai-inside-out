"""Export the data that the "From base model to chat" page shows.

    uv run python -m lessons.m05_llms.l02_base_to_chat.export

Writes to web/public/data/m05_llms/l02_base_to_chat/. Running it twice gives identical files.
Needs the two SmolLM2-135M models (about 270 MB each) and three more tokenizers (a few MB each),
downloaded from Hugging Face on the first run. Generation is greedy, so nothing is random.

* ``streams.json``: one conversation of two exchanges, written and tokenized the way four real
  chat templates do it, with and without a system prompt. For SmolLM2 the assistant turns are
  generated here, token by token, with the five most likely candidates at each step.
* ``base_vs_chat.json``: the same question given to the base model and to the chat model, with
  and without the chat template.
"""

from __future__ import annotations

from transformers import AutoTokenizer

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l02_base_to_chat.base_to_chat import (
    TEMPLATES,
    Piece,
    assistant_mask,
    render,
    render_pieces,
)
from lessons.m05_llms.l02_base_to_chat.with_transformers import (
    BASE_MODEL,
    CHAT_MODEL,
    TOKENIZERS,
    chat,
    continue_text,
    load,
    reply_text,
    tokenize_pieces,
)

LESSON = "m05_llms/l02_base_to_chat"
SEED = 0

SYSTEM = "You are a helpful assistant. Answer in one short sentence."
USER_TURNS = ("What is the capital of France?", "And of Italy?")
MAX_NEW_TOKENS = 40
LICENSES = {
    "smollm2": "Apache-2.0",
    "qwen3": "Apache-2.0",
    "phi3": "MIT",
    "tinyllama": "Apache-2.0",
}
NOTES = {
    "smollm2": "SmolLM2 uses the ChatML format, and adds a system prompt of its own when you give none.",
    "qwen3": "Qwen3 uses ChatML too, with other token ids. Its own template also adds an empty "
    "<think> block before the reply, left out here.",
    "phi3": "In Phi-3 each role marker is one special token.",
    "tinyllama": "In TinyLlama the role markers are plain text. Only the end-of-turn marker is special.",
}


def converse(model, tokenizer, system: str | None) -> tuple[list[dict], list[list[dict]]]:
    """Run the two exchanges with the chat model. Returns the messages and the generation steps."""
    messages = [{"role": "system", "content": system}] if system else []
    generations = []
    for user_text in USER_TURNS:
        messages.append({"role": "user", "content": user_text})
        steps = chat(model, tokenizer, messages, MAX_NEW_TOKENS)
        if steps[-1]["id"] != tokenizer.eos_token_id:
            raise RuntimeError(
                "The reply did not end within the token budget; pick another prompt."
            )
        generations.append(steps)
        messages.append({"role": "assistant", "content": reply_text(steps, tokenizer)})
    return messages, generations


def build_stream(key: str, tokenizer, messages: list[dict]) -> dict:
    """One template applied to the whole conversation.

    The last message is the assistant's second reply. It is written the way the model sees it
    while generating: the earlier messages, the generation prompt, then the reply's own tokens.
    """
    template = TEMPLATES[key]
    history, reply = messages[:-1], messages[-1]["content"]
    rendered = render(history, template)
    expected = tokenizer.apply_chat_template(history, tokenize=False, add_generation_prompt=True)
    if rendered != expected:
        raise RuntimeError(f"The from-scratch template for {key} differs from the tokenizer's.")
    pieces = render_pieces(history, template)
    open_turn = pieces[-1].message
    pieces.append(Piece(reply, open_turn, "assistant", "content"))
    pieces.append(Piece(template.end, open_turn, "assistant", "end"))
    tokens = tokenize_pieces(tokenizer, pieces)
    graded = assistant_mask([t["role"] for t in tokens], [t["part"] for t in tokens])
    for token, is_graded in zip(tokens, graded):
        token["graded"] = is_graded
    roles = [next(t["role"] for t in tokens if t["message"] == m) for m in range(open_turn + 1)]
    return {
        "rendered": rendered + reply + template.end,
        "roles": roles,  # the role of each message, in the order they appear in the stream
        "tokens": tokens,
        "n_tokens": len(tokens),
        "n_special": sum(t["special"] for t in tokens),
        "n_graded": sum(graded),
    }


def check_generated_ids(stream: dict, generations: list[list[dict]]) -> None:
    """The assistant tokens of the SmolLM2 stream must be exactly the ids the model generated."""
    in_stream = [t["id"] for t in stream["tokens"] if t["graded"]]
    generated = [step["id"] for steps in generations for step in steps]
    if in_stream != generated:
        raise RuntimeError("The tokenized replies differ from the generated tokens.")


def build_streams() -> dict:
    model, chat_tokenizer = load(CHAT_MODEL)
    tokenizers = {
        key: chat_tokenizer if key == "smollm2" else AutoTokenizer.from_pretrained(model_id)
        for key, model_id in TOKENIZERS.items()
    }
    variants = {}
    for variant, system in (("system", SYSTEM), ("no_system", None)):
        messages, generations = converse(model, chat_tokenizer, system)
        variants[variant] = {
            "messages": messages,
            # One list per assistant turn: the tokens SmolLM2 produced and their rivals.
            "generations": generations,
            "streams": {key: build_stream(key, tokenizers[key], messages) for key in TEMPLATES},
        }
        check_generated_ids(variants[variant]["streams"]["smollm2"], generations)
    return {
        "chat_model": CHAT_MODEL,
        "templates": [
            {
                "id": key,
                "name": TEMPLATES[key].name,
                "tokenizer": TOKENIZERS[key],
                "license": LICENSES[key],
                "note": NOTES[key],
                "end_token": TEMPLATES[key].end,
                "vocab_size": len(tokenizers[key]),
            }
            for key in TEMPLATES
        ],
        "variants": variants,
    }


def build_base_vs_chat() -> dict:
    """Four runs of one question: two models, each with raw text and with the templated text."""
    question = USER_TURNS[0]
    # The chat model's own template: ChatML with SmolLM2's default system prompt in front.
    templated = render([{"role": "user", "content": question}], TEMPLATES["smollm2"])
    runs = []
    for model_id, name in ((BASE_MODEL, "base"), (CHAT_MODEL, "chat")):
        model, tokenizer = load(model_id)
        for input_kind, prompt in (("raw", question), ("template", templated)):
            output = continue_text(model, tokenizer, prompt, MAX_NEW_TOKENS)
            runs.append(
                {
                    "model": name,
                    "model_id": model_id,
                    "input": input_kind,
                    "prompt": prompt,
                    "output": output,
                    "stopped": output.endswith(tokenizer.eos_token),  # ended its own turn?
                }
            )
    return {"question": question, "max_new_tokens": MAX_NEW_TOKENS, "runs": runs}


def main() -> None:
    seed_everything(SEED)
    path = write_json(LESSON, "streams", build_streams(), seed=SEED, digits=4)
    print(f"wrote {path}")
    path = write_json(LESSON, "base_vs_chat", build_base_vs_chat(), seed=SEED)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
