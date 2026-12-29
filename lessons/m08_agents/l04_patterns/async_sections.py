"""Sectioning with a hosted model: the same pattern on a real async client.

``parallel_sections`` in ``patterns.py`` only tells a simulated clock that its calls
overlap. Here they do overlap: ``asyncio.gather`` starts every request at once and waits
for the slowest. It needs the optional API packages and a key, so nothing here runs in
the tests except against a fake client:

    uv sync --group api
    ANTHROPIC_API_KEY=... uv run python -m lessons.m08_agents.l04_patterns.async_sections
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

MODEL = "claude-opus-5-6"


# region: gather
async def ask_async(client: Any, prompt: str) -> str:
    """One call. ``await`` hands control back while the server is writing."""
    reply = await client.messages.create(
        model=MODEL, max_tokens=2048, messages=[{"role": "user", "content": prompt}]
    )
    return "".join(block.text for block in reply.content if block.type == "text")


async def sections_async(client: Any, text: str, sections: Mapping[str, str]) -> str:
    """The sectioning pattern: every call starts now, and we wait for the slowest."""
    answers = await asyncio.gather(
        *(ask_async(client, template.format(input=text)) for template in sections.values())
    )
    return "\n".join(f"{name}: {answer}" for name, answer in zip(sections, answers))


# endregion


def main() -> None:
    from anthropic import AsyncAnthropic

    from lessons.m08_agents.l04_patterns.tasks import SECTIONS, SNIPPETS

    print(asyncio.run(sections_async(AsyncAnthropic(), SNIPPETS["find_user"], SECTIONS)))


if __name__ == "__main__":
    main()
