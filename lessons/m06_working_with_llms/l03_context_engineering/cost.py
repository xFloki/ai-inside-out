"""What a conversation costs, with and without prompt caching.

Providers charge per token, with one price for what the model reads (input) and a
higher one for what it writes (output). Because every call sends the whole context
again, the input side grows with the square of the conversation's length.

Prompt caching softens this. The provider keeps the internal state of a prompt it
has just processed. If the next prompt starts with exactly the same tokens, that
shared start (the prefix) is read from the cache at a fraction of the input price,
and only the rest is processed from scratch. One changed token early in the prompt
makes everything after it a miss.

This file models the simplest version: after each call the whole prompt is in the
cache, and the next call reads the longest prefix the two prompts share. Real
caches also expire after minutes of silence and have a minimum prefix length;
both are ignored here.

Print the comparison from the repository root:

    uv run python -m lessons.m06_working_with_llms.l03_context_engineering.demo
"""

from __future__ import annotations

from dataclasses import dataclass

from lessons.m06_working_with_llms.l03_context_engineering.context import (
    Block,
    Call,
)


# region: prices
@dataclass(frozen=True)
class Prices:
    """Dollars per million tokens."""

    input: float
    output: float
    cache_write: float  # input tokens that are also stored in the cache
    cache_read: float  # input tokens found in the cache


#: Three published price lists, read on 2026-12-29 from Anthropic's pricing page
#: (https://platform.claude.com/docs/en/about-claude/pricing). The cache write is the
#: 5-minute one. Prices change: check the provider's page before you rely on them.
PRICE_LISTS = {
    "Claude Haiku 5.5": Prices(input=0.10, output=0.50, cache_write=0.125, cache_read=0.01),
    "Claude Sonnet 5.6": Prices(input=2.00, output=10.00, cache_write=2.50, cache_read=0.10),
    "Claude Opus 5.6": Prices(input=4.00, output=20.00, cache_write=5.00, cache_read=0.20),
}
DEFAULT_PRICES = PRICE_LISTS["Claude Sonnet 5.6"]


# endregion


# region: prefix
def shared_prefix_tokens(prompt: list[Block], previous: list[Block]) -> int:
    """Tokens at the start of ``prompt`` that the previous prompt also started with."""
    shared = 0
    for block, before in zip(prompt, previous, strict=False):
        if block != before:
            break
        shared += block.tokens
    return shared


# endregion


@dataclass(frozen=True)
class Usage:
    """Token counts of one call, split the way a provider's bill splits them."""

    prompt: int
    cached: int  # the part of the prompt read from the cache
    output: int
    summary_input: int = 0  # the extra call a compaction makes
    summary_output: int = 0


# region: usage
def usage_by_call(calls: list[Call]) -> list[Usage | None]:
    """What each call sent, read from the cache and got back. ``None`` for a rejected call."""
    out: list[Usage | None] = []
    previous: list[Block] = []
    for call in calls:
        if not call.fits:
            out.append(None)  # a rejected call is not billed and leaves nothing in the cache
            continue
        summary_in, summary_out = call.summary_call or (0, 0)
        cached = shared_prefix_tokens(call.blocks, previous)
        out.append(Usage(call.prompt_tokens, cached, call.output_tokens, summary_in, summary_out))
        previous = call.blocks
    return out


def usage_of(calls: list[Call]) -> list[Usage]:
    """The usage of every call that was accepted."""
    return [usage for usage in usage_by_call(calls) if usage is not None]


def cost(usage: Usage, prices: Prices, *, caching: bool) -> float:
    """Dollars for one call."""
    million = 1_000_000
    extra = usage.summary_input * prices.input + usage.summary_output * prices.output
    writes = usage.output * prices.output
    if caching:
        fresh = usage.prompt - usage.cached
        reads = usage.cached * prices.cache_read + fresh * prices.cache_write
    else:
        reads = usage.prompt * prices.input
    return (reads + writes + extra) / million


# endregion


def total_cost(calls: list[Call], prices: Prices, *, caching: bool) -> float:
    return sum(cost(usage, prices, caching=caching) for usage in usage_of(calls))
