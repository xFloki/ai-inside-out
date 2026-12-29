"""The context window as a budget, and four ways to stay inside it.

A model has no memory between calls. Every call sends the whole context again:
the system prompt, the tool definitions and the conversation so far. The context
window is the most the model can read in one call, so a long conversation needs a
rule for what to keep. This file replays one conversation under four rules:

    keep_everything      send it all (and get rejected when it no longer fits)
    sliding_window       drop the oldest rounds
    clear_tool_results   blank out old tool results, keep the dialogue
    compact              replace old rounds with a summary written by the model

Print the comparison from the repository root:

    uv run python -m lessons.m06_working_with_llms.l04_context_engineering.demo
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from lessons.common.llm import LLM, estimate_tokens
from lessons.m06_working_with_llms.l04_context_engineering.conversation import (
    EVENTS,
    FACTS,
    SYSTEM_PROMPT,
    TOOLS_TEXT,
    Event,
)

WINDOW = 2048  # tokens the model can read in one call (tiny on purpose, see the README)
RESERVE = 256  # tokens kept free for the answer
KEEP_ROUNDS = 2  # rounds a compaction leaves untouched
CLEARED = "[tool result cleared to save space]"
SUMMARY_INSTRUCTION = (
    "Summarize this support conversation for the agent who will continue it. Keep every "
    "order number, date, amount, address, name and promise that may be needed later. "
    "Use at most 120 words."
)

Counter = Callable[[str], int]
Summarizer = Callable[[str], str]


# region: block
@dataclass(frozen=True)
class Block:
    """One piece of the context: a prompt, a message, a tool result or a summary."""

    id: str  # "system", "tools", "e07" (event 7), "summary-1"
    kind: str  # system, tools, user, assistant, tool_call, tool_result, summary
    text: str
    tokens: int
    round: int = -1  # which round of the conversation it belongs to


def total(blocks: list[Block]) -> int:
    return sum(block.tokens for block in blocks)


# endregion


@dataclass(frozen=True)
class Managed:
    """What a strategy did before a call: the history to send, and what it cost."""

    history: list[Block]
    note: str = ""  # what changed, in words
    summary_call: tuple[int, int] | None = None  # (input, output) tokens of an extra model call


# A strategy receives the history (everything after the system prompt and the tools),
# the number of tokens the history may use, and the current round. It returns the
# history to send. Blocks of the current round are never touched.
Strategy = Callable[[list[Block], int, int], Managed]


def keep_everything(history: list[Block], room: int, current_round: int) -> Managed:
    return Managed(history)


# region: sliding_window
def sliding_window(history: list[Block], room: int, current_round: int) -> Managed:
    """Forget whole rounds, oldest first, until the rest fits."""
    dropped = 0
    while total(history) > room and history[0].round < current_round:
        oldest = history[0].round
        history = [block for block in history if block.round != oldest]
        dropped += 1
    return Managed(history, f"dropped {dropped} round(s)" if dropped else "")


# endregion


# region: clear_tool_results
def make_clear_tool_results(count: Counter) -> Strategy:
    stub_tokens = count(CLEARED)

    def clear_tool_results(history: list[Block], room: int, current_round: int) -> Managed:
        """Blank out tool results, oldest first. The dialogue around them stays."""
        history = list(history)
        cleared = 0
        for index, block in enumerate(history):
            if total(history) <= room:
                break
            old_result = block.kind == "tool_result" and block.round < current_round
            if old_result and block.text != CLEARED:
                history[index] = replace(block, text=CLEARED, tokens=stub_tokens)
                cleared += 1
        note = f"cleared {cleared} tool result(s)" if cleared else ""
        if total(history) > room:  # nothing left to clear: fall back to forgetting rounds
            rest = sliding_window(history, room, current_round)
            return Managed(rest.history, "; ".join(n for n in (note, rest.note) if n))
        return Managed(history, note)

    return clear_tool_results


# endregion


# region: compact
def make_compact(summarize: Summarizer, count: Counter) -> Strategy:
    summaries = 0

    def compact(history: list[Block], room: int, current_round: int) -> Managed:
        """When the history no longer fits, replace all but the last rounds with a summary."""
        nonlocal summaries
        if total(history) <= room:
            return Managed(history)
        first_kept = current_round - KEEP_ROUNDS + 1
        old = [block for block in history if block.round < first_kept]
        kept = [block for block in history if block.round >= first_kept]
        if not old:
            return Managed(history)

        prompt = SUMMARY_INSTRUCTION + "\n\n" + transcript(old)
        text = summarize(prompt)
        summaries += 1
        summary = Block(f"summary-{summaries}", "summary", text, count(text), first_kept - 1)
        note = f"compacted {total(old)} tokens into {summary.tokens}"
        return Managed([summary, *kept], note, (count(prompt), summary.tokens))

    return compact


def transcript(blocks: list[Block]) -> str:
    """Blocks as plain text, the way they are shown to the summarizing model."""
    return "\n\n".join(f"[{block.kind}]\n{block.text}" for block in blocks)


def llm_summarizer(llm: LLM) -> Summarizer:
    return lambda prompt: llm.complete(prompt, max_tokens=220).strip()


# endregion


@dataclass(frozen=True)
class Call:
    """One model call of the replay: what was sent and what came back."""

    event: int  # index of the event this call produced
    round: int
    blocks: list[Block]  # the whole prompt, in order
    prompt_tokens: int
    output_tokens: int
    fits: bool  # False: prompt + reserve is larger than the window, the call is rejected
    note: str
    summary_call: tuple[int, int] | None
    facts: list[str]  # per fact: "unsaid", "kept" or "lost"
    needs: list[bool]  # per fact: does the answer to this call repeat it?

    @property
    def blind(self) -> list[int]:
        """Facts the answer needs that the strategy has removed from the context."""
        return [
            i
            for i, (status, needed) in enumerate(zip(self.facts, self.needs, strict=True))
            if needed and status == "lost"
        ]


# region: replay
def replay(
    strategy: Strategy,
    *,
    count: Counter = estimate_tokens,
    events: tuple[Event, ...] = EVENTS,
    window: int = WINDOW,
    reserve: int = RESERVE,
) -> list[Call]:
    """Replay the conversation. Before every model call the strategy edits the history."""
    pinned = [
        Block("tools", "tools", TOOLS_TEXT, count(TOOLS_TEXT)),
        Block("system", "system", SYSTEM_PROMPT, count(SYSTEM_PROMPT)),
    ]
    room = window - reserve - total(pinned)  # tokens the history may use
    history: list[Block] = []
    said = ""  # everything said so far, whether or not it is still in the context
    calls: list[Call] = []
    current_round = -1

    for index, event in enumerate(events):
        if event.kind == "user":
            current_round += 1
        if event.kind in ("assistant", "tool_call"):  # the model is called to produce this event
            managed = strategy(history, room, current_round)
            history = managed.history
            blocks = pinned + history
            calls.append(
                Call(
                    event=index,
                    round=current_round,
                    blocks=blocks,
                    prompt_tokens=total(blocks),
                    output_tokens=count(event.text),
                    fits=total(blocks) + reserve <= window,
                    note=managed.note,
                    summary_call=managed.summary_call,
                    facts=fact_status(blocks, said),
                    needs=facts_needed(event.text, said),
                )
            )
        block = Block(f"e{index:02d}", event.kind, event.text, count(event.text), current_round)
        history = [*history, block]
        said += "\n" + event.text
    return calls


# endregion


def fact_status(blocks: list[Block], said: str) -> list[str]:
    """For each fact: not said yet, still in the context, or said but no longer there."""
    context = "\n".join(block.text for block in blocks)

    def present(text: str, spellings: tuple[str, ...]) -> bool:
        return any(spelling in text for spelling in spellings)

    return [
        "unsaid"
        if not present(said, spellings)
        else "kept"
        if present(context, spellings)
        else "lost"
        for _, spellings in FACTS
    ]


def facts_needed(answer: str, said: str) -> list[bool]:
    """Which facts the recorded answer repeats, so the model had to know them."""
    return [
        any(s in said for s in spellings) and any(s in answer for s in spellings)
        for _, spellings in FACTS
    ]


def strategies(summarize: Summarizer, count: Counter) -> dict[str, Strategy]:
    """The four strategies, freshly built (compaction keeps a counter between calls)."""
    return {
        "keep_everything": keep_everything,
        "sliding_window": sliding_window,
        "clear_tool_results": make_clear_tool_results(count),
        "compact": make_compact(summarize, count),
    }
