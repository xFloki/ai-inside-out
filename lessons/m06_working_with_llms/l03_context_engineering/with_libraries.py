"""The same ideas with the Claude API: count, cache, and let the server manage the context.

The rest of this lesson builds everything by hand so that you can see it. In an
application you call a provider, and the provider already has each part:

* an endpoint that counts the tokens of a prompt without running the model,
* a cache for the start of the prompt, reported call by call in ``usage``,
* two server-side strategies that match ``clear_tool_results`` and ``compact``.

The functions take the client as an argument, so the tests pass a stand-in and no
key or network is needed. To run them for real, install the ``api`` extra, sign in
(``ant auth login``, or set ``ANTHROPIC_API_KEY``) and pass ``anthropic.Anthropic()``.
Parameter names and beta headers were read from Anthropic's documentation on
2026-12-29 (https://platform.claude.com/docs/en/build-with-claude/prompt-caching and
.../context-editing, .../compaction). The two beta features can change.
"""

from __future__ import annotations

from typing import Any

from lessons.m06_working_with_llms.l03_context_engineering.cost import Usage

MODEL = "claude-opus-5-6"


# region: count
def count_prompt_tokens(client: Any, system: str, messages: list[dict]) -> int:
    """How many tokens a prompt is, counted by the provider. The model does not run."""
    counted = client.messages.count_tokens(model=MODEL, system=system, messages=messages)
    return counted.input_tokens


# endregion


# region: cache
def ask_with_cache(client: Any, system: str, messages: list[dict]) -> Any:
    """One call. ``cache_control`` asks the API to cache the prompt up to its last block."""
    return client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=system,
        messages=messages,
        cache_control={"type": "ephemeral"},  # kept for 5 minutes, renewed by every read
    )


def usage_of_response(response: Any) -> Usage:
    """The bill of one call, in the terms this lesson uses."""
    usage = response.usage
    read = usage.cache_read_input_tokens or 0  # found in the cache: the cheap part
    written = usage.cache_creation_input_tokens or 0  # new, and stored for the next call
    fresh = usage.input_tokens  # new, and not stored
    return Usage(prompt=read + written + fresh, cached=read, output=usage.output_tokens)


# endregion


# region: server_side
#: Old tool results are replaced by a placeholder on the server: ``clear_tool_results``.
CLEAR_TOOL_RESULTS = {
    "betas": ["context-management-2025-06-27"],
    "context_management": {"edits": [{"type": "clear_tool_uses_20250919"}]},
}

#: Old turns are replaced by a summary the model writes: ``compact``.
#: By default this starts at 150,000 input tokens.
COMPACT = {
    "betas": ["compact-2026-01-12"],
    "context_management": {"edits": [{"type": "compact_20260112"}]},
}


def ask_managed(client: Any, messages: list[dict], strategy: dict) -> Any:
    """One call in which the server edits the context when it grows too large.

    With ``COMPACT``, append ``response.content`` to ``messages`` as it is: it can hold
    a compaction block, and the next request needs it to stand in for the old turns.
    """
    return client.beta.messages.create(model=MODEL, max_tokens=16000, messages=messages, **strategy)


# endregion
