"""What the model really receives, and the same call through a provider's library.

A chat model reads one list of tokens, like any other language model. The roles
(system, user, assistant) are turned into text by the model's *chat template*, with
special tokens that mark where each message starts and ends.

    uv run python -m lessons.m06_working_with_llms.l01_prompting.with_libraries

prints the template of Qwen3 around the full prompt (it downloads the tokenizer, 11 MB).
"""

from __future__ import annotations

from typing import Any

from lessons.common.llm import LLM, Message
from lessons.m06_working_with_llms.l01_prompting.prompts import PromptParts, build_messages
from lessons.m06_working_with_llms.l01_prompting.tickets import TICKETS

FULL = PromptParts(role=True, instruction=True, definitions=True, examples=True, format=True)


# region: template
def as_model_input(tokenizer: Any, messages: list[Message]) -> str:
    """The text a chat model continues: the messages inside its chat template."""
    return tokenizer.apply_chat_template(
        [{"role": m.role, "content": m.content} for m in messages],
        tokenize=False,  # return the text, so that we can read it
        add_generation_prompt=True,  # end where the assistant's answer begins
        enable_thinking=False,  # Qwen3's switch: answer directly, as in the recording
    )


# endregion


# region: route
def route(llm: LLM, message: str) -> str:
    """One message in, one queue name out. Any model behind ``LLM`` will do."""
    return llm.chat(build_messages(FULL, message), max_tokens=16).text.strip()


# endregion


def main() -> None:
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-1.7B")
    print(as_model_input(tokenizer, build_messages(FULL, TICKETS[0].text)))


if __name__ == "__main__":
    main()
