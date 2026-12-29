"""The same ticket through the Claude API, which runs the grammar on its servers.

You send a schema, here as a Pydantic class. The provider compiles it into a grammar
and masks the tokens while the model writes, as ``constrain.py`` does.

    uv run python -m lessons.m06_working_with_llms.l02_structured_output.with_libraries

prints the schema that Pydantic derives. With ``AIO_LLM=anthropic`` and your own API key
it also sends one message, which costs a fraction of a cent.
"""

from __future__ import annotations

import json
import os
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from lessons.m06_working_with_llms.l02_structured_output.extract import SYSTEM
from lessons.m06_working_with_llms.l02_structured_output.tickets import TICKETS

MODEL = "claude-opus-5-6"  # checked on 2026-12-29


# region: claude
class SupportTicket(BaseModel):
    """The four fields the help desk needs."""

    queue: Literal["billing", "shipping", "technical", "account"]
    urgent: bool = Field(description="True only if waiting a day causes harm or loss.")
    order_id: int | None = Field(description="Null when the message has no order number.")
    summary: str = Field(description="The problem in under ten words.")


def extract_ticket(client: Any, message: str) -> SupportTicket | None:
    """One message to one ticket. ``None`` when there is no complete answer to trust."""
    try:
        response = client.messages.parse(
            model=MODEL,
            max_tokens=2000,
            system=SYSTEM,
            messages=[{"role": "user", "content": message}],
            output_format=SupportTicket,
        )
    except ValidationError:  # the text was cut or did not fit the class
        return None
    if response.stop_reason != "end_turn":  # a refusal, or no room to finish
        return None
    return response.parsed_output


# endregion


def main() -> None:
    print(json.dumps(SupportTicket.model_json_schema()["properties"], indent=2))
    if os.environ.get("AIO_LLM") != "anthropic":
        print("\nSet AIO_LLM=anthropic to send one message with your own API key.")
        return
    import anthropic

    print("\n" + TICKETS[3].text)
    print(extract_ticket(anthropic.Anthropic(), TICKETS[3].text))


if __name__ == "__main__":
    main()
