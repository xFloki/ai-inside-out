"""The same helper as a subagent of the Claude Agent SDK.

The SDK is not a dependency of this course. It needs an API key and calls a paid model:

    uv run --with claude-agent-sdk python -m lessons.m08_agents.l05_multi_agent.with_agent_sdk

Checked by hand with version 0.2.205 in December 2026: the names and arguments are right. The
request itself was not sent.
"""

from __future__ import annotations

import asyncio

# region: sdk
from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions, query

researcher = AgentDefinition(
    description="Reads the pages about one model and returns the facts.",
    prompt="Do what the brief says. Answer in one line and name your source.",
    tools=["Read", "Grep"],
)
options = ClaudeAgentOptions(
    allowed_tools=["Agent", "Read", "Grep"],  # "Agent" is the delegate tool
    agents={"researcher": researcher},
)


async def ask(question: str) -> None:
    async for message in query(prompt=question, options=options):
        print(message)


# endregion

if __name__ == "__main__":
    asyncio.run(ask("Compare the three models described in docs/. One researcher per model."))
