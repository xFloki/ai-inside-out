"""The same turn with a schema instead of a text format.

    uv run python -m lessons.m13_capstones.c05_secret_word.with_libraries

``agents.py`` asks for ``NOTE: … CLUE: …`` in plain text and reads it back with regular
expressions, because that works with any model. Most servers can also be held to a schema:
the OpenAI SDK sends the JSON schema of a pydantic class, the server only lets the model
produce text that matches it, and the SDK hands back a typed object.

Needs an OpenAI-compatible server. Set ``AIO_OPENAI_BASE_URL`` and ``AIO_OPENAI_MODEL``.
"""

from __future__ import annotations

import os

from openai import OpenAI
from pydantic import BaseModel, Field

from lessons.common.seeds import make_rng
from lessons.m13_capstones.c05_secret_word.agents import system_prompt
from lessons.m13_capstones.c05_secret_word.game import View, deal, view_for
from lessons.m13_capstones.c05_secret_word.words import PACKS


# region: structured
class Private(BaseModel):
    """A lit player's thoughts. Goes back into the agent's own context and nowhere else."""

    note: str = Field(description="one short sentence about your reasoning")
    suspect: str = Field(description="the player you suspect most right now, or nobody")


class ClueReply(BaseModel):
    private: Private
    clue: str = Field(description="one word, said out loud to everyone")


def ask_for_clue(client: OpenAI, model: str, view: View) -> ClueReply:
    said = ", ".join(f"{clue.player}: {clue.word}" for clue in view.clues) or "none yet"
    ask = f"Round {view.round} of 2. Clues so far: {said}. Give your clue as JSON."
    completion = client.chat.completions.parse(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt(view)},
            {"role": "user", "content": ask},
        ],
        response_format=ClueReply,  # the schema travels with the request
        max_tokens=150,
    )
    reply = completion.choices[0].message.parsed
    if reply is None:
        raise ValueError("The model did not return an answer that fits the schema.")
    return reply


# endregion


def main() -> None:
    client = OpenAI(
        base_url=os.environ.get("AIO_OPENAI_BASE_URL", "http://localhost:11434/v1"),
        api_key=os.environ.get("AIO_OPENAI_API_KEY", "not-needed"),
    )
    model = os.environ.get("AIO_OPENAI_MODEL", "qwen3:8b")
    pack = PACKS[0]
    setup = deal(make_rng(0), pack.topic, pack.candidates)
    speaker = next(name for name in setup.order if name != setup.unlit)
    reply = ask_for_clue(client, model, view_for(setup, speaker, (), "clue", 1))
    print(f"{speaker} keeps: {reply.private.note} (suspects {reply.private.suspect})")
    print(f"{speaker} says:  {reply.clue}")


if __name__ == "__main__":
    main()
