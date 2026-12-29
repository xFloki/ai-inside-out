"""The same switch on a real language model: Qwen3-0.6B with thinking off and on.

    uv run python -m lessons.m05_llms.l06_reasoning.with_a_real_model

Qwen3 is a reasoning model: its chat template has a flag that lets it write a block
of thoughts before the answer. The model (about 1.2 GB) is downloaded from Hugging
Face the first time; each answer takes up to a minute on a laptop CPU.
"""

from __future__ import annotations

from lessons.common.llm import LocalLLM, Message
from lessons.common.seeds import seed_everything

QUESTION = "What is 23 + 48 + 19? Answer with one number."


# region: real
def ask(question: str, thinking: bool) -> tuple[str, str, int]:
    """Ask Qwen3-0.6B once. Returns its thoughts, its answer and the tokens it wrote."""
    llm = LocalLLM("Qwen/Qwen3-0.6B", thinking=thinking)
    reply = llm.chat([Message.user(question)], max_tokens=1024)
    return llm.last_thinking, reply.text, reply.usage.output_tokens


# endregion


def main() -> None:
    seed_everything(0)
    print(QUESTION, "\n")
    for thinking in (False, True):
        thoughts, answer, n_tokens = ask(QUESTION, thinking)
        print(f"thinking {'on ' if thinking else 'off'} ({n_tokens} tokens written)")
        if thoughts:
            print(f"  thoughts: {thoughts.strip()[:400]}{' …' if len(thoughts) > 400 else ''}")
        print(f"  answer:   {answer.strip()}\n")


if __name__ == "__main__":
    main()
