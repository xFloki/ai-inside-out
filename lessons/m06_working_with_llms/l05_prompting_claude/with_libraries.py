"""Send the request with Anthropic's Python library, and read the answer safely."""

from __future__ import annotations

from typing import Any


# region: send
def send(client: Any, request: dict[str, Any]) -> str | None:
    """The text of the reply. ``None`` when there is no complete reply to use."""
    response = client.messages.create(**request)
    if response.stop_reason != "end_turn":  # a refusal, or max_tokens reached
        return None
    # Thinking arrives in blocks of its own, before the text.
    return "".join(block.text for block in response.content if block.type == "text")


# endregion
