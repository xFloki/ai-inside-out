"""From base model to chat: chat templates and the instruction-tuning loss mask, from scratch.

A language model reads one flat sequence of tokens. A "conversation" is a convention laid on top:
a chat template writes the messages one after another as plain text, with marker tokens that say
who is speaking and where each turn ends. This file renders four real templates by hand and
builds the labels used to fine-tune a base model into a chat model. No model is needed here;
`with_transformers.py` checks every string against the real tokenizers.

Run the demo from the repository root:

    uv run python -m lessons.m05_llms.l02_base_to_chat.base_to_chat
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

Message = dict[str, str]  # {"role": "system" | "user" | "assistant", "content": "..."}

IGNORE = -100  # the label PyTorch's cross-entropy skips


# region: chatml
def render_chatml(messages: Sequence[Message], add_generation_prompt: bool = True) -> str:
    """Write a conversation the way ChatML models (SmolLM2, Qwen and many others) were trained.

    Every turn becomes ``<|im_start|>role``, a newline, the text, ``<|im_end|>`` and a newline.
    The generation prompt is an assistant turn left open: the model continues from there.
    """
    text = ""
    for message in messages:
        text += f"<|im_start|>{message['role']}\n{message['content']}<|im_end|>\n"
    if add_generation_prompt:
        text += "<|im_start|>assistant\n"
    return text


# endregion


# region: templates
@dataclass(frozen=True)
class Template:
    """A chat format: what goes before and after the text of each turn."""

    name: str
    header: str  # before the text; "{role}" is replaced by system, user or assistant
    end: str  # the end-of-turn marker, right after the text
    sep: str = "\n"  # between turns
    default_system: str | None = None  # inserted when the conversation has no system message


TEMPLATES = {
    "smollm2": Template(
        "ChatML (SmolLM2)",
        header="<|im_start|>{role}\n",
        end="<|im_end|>",
        default_system="You are a helpful AI assistant named SmolLM, trained by Hugging Face",
    ),
    "qwen3": Template("ChatML (Qwen3)", header="<|im_start|>{role}\n", end="<|im_end|>"),
    "phi3": Template("Phi-3", header="<|{role}|>\n", end="<|end|>"),
    "tinyllama": Template("Zephyr (TinyLlama)", header="<|{role}|>\n", end="</s>"),
}
# endregion


@dataclass(frozen=True)
class Piece:
    """A stretch of the rendered text, and where it came from."""

    text: str
    message: int  # index of the message it belongs to; the generation prompt gets len(messages)
    role: str
    part: str  # "header", "content", "end" or "sep"


# region: render
def render_pieces(
    messages: Sequence[Message], template: Template, add_generation_prompt: bool = True
) -> list[Piece]:
    """The rendered conversation as labeled pieces. Joining their texts gives the full string."""
    if template.default_system is not None and messages[0]["role"] != "system":
        messages = [{"role": "system", "content": template.default_system}, *messages]
    pieces = []
    for i, message in enumerate(messages):
        role = message["role"]
        pieces.append(Piece(template.header.format(role=role), i, role, "header"))
        pieces.append(Piece(message["content"], i, role, "content"))
        pieces.append(Piece(template.end, i, role, "end"))
        pieces.append(Piece(template.sep, i, role, "sep"))
    if add_generation_prompt:  # an assistant turn left open
        header = template.header.format(role="assistant")
        pieces.append(Piece(header, len(messages), "assistant", "header"))
    return pieces


def render(
    messages: Sequence[Message], template: Template, add_generation_prompt: bool = True
) -> str:
    return "".join(piece.text for piece in render_pieces(messages, template, add_generation_prompt))


# endregion


# region: loss_mask
def assistant_mask(roles: Sequence[str], parts: Sequence[str]) -> list[bool]:
    """Which tokens the model is trained to produce: the assistant's words and its end-of-turn.

    ``roles[i]`` and ``parts[i]`` say which turn token ``i`` belongs to and whether it is header,
    content, end marker or separator.
    """
    return [role == "assistant" and part in ("content", "end") for role, part in zip(roles, parts)]


def build_training_example(
    token_ids: Sequence[int], roles: Sequence[str], parts: Sequence[str]
) -> tuple[list[int], list[int]]:
    """Inputs and labels for instruction tuning on one conversation.

    The loss is still next-token prediction over the whole stream, but every label outside the
    assistant's turns is replaced by ``IGNORE``. The model reads the system and user text; it is
    only graded on what the assistant says, including the token that ends its turn.

    Each label sits at its own token's position, as `transformers` expects: it shifts them by one
    itself. In a loop of your own, compare ``logits[:-1]`` with ``labels[1:]``.
    """
    mask = assistant_mask(roles, parts)
    labels = [token if keep else IGNORE for token, keep in zip(token_ids, mask)]
    return list(token_ids), labels


# endregion


def main() -> None:
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is the capital of France?"},
    ]
    print("The conversation:")
    for message in messages:
        print(f"  {message['role']:>9}: {message['content']}")

    print("\nWhat a ChatML model reads (one string):")
    print(repr(render_chatml(messages)))

    print("\nThe same conversation in each format:")
    for key, template in TEMPLATES.items():
        print(f"  {key:<10} {render(messages, template)!r}")

    print("\nLabels for instruction tuning, on a stream of 9 tokens (ids are made up):")
    roles = ["user"] * 4 + ["assistant"] * 5
    parts = ["header", "content", "end", "sep", "header", "content", "content", "end", "sep"]
    ids, labels = build_training_example([1, 20, 2, 3, 1, 30, 31, 2, 3], roles, parts)
    print("  token ids:", ids)
    print("  labels:   ", labels, f" ({IGNORE} = not graded)")


if __name__ == "__main__":
    main()
