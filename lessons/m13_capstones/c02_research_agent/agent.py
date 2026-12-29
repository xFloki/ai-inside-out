"""The agent: one loop around a language model, with tools from any number of MCP servers.

    question → [ model picks a tool → a server runs it → the model reads the result ] → notes

The loop only collects evidence. ``report.py`` turns the notes into an answer.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from lessons.common.llm import (
    INVALID_ARGUMENTS_KEY,
    LLM,
    Completion,
    Message,
    ToolCall,
    ToolSpec,
)
from lessons.m13_capstones.c02_research_agent.mcp import Client

# region: system
SYSTEM = """You are a research agent. You answer a question with an archive of documents. You
know nothing about its subject: every fact must come from a document you have read.

Make one tool call at a time and wait for its result. Work like this:
1. search_archive with two to four keywords.
2. read_document with the most promising id.
3. save_quote with the one to three sentences that answer the question, copied exactly.
4. If a part of the question is still open, search again with other keywords. A name you
found in one document may be the key to the next one.
When the saved quotes answer the whole question, or the archive has no answer, stop calling
tools and write: DONE"""
# endregion


@dataclass
class Step:
    """One tool call: what the model asked for and what it got back."""

    turn: int  # calls made in the same model reply share a turn
    tool: str
    arguments: dict[str, Any]
    result: str
    status: str  # "ok", "error" (the tool refused) or "repeat" (the loop refused)


@dataclass
class Research:
    question: str
    steps: list[Step] = field(default_factory=list)
    notes: list[tuple[str, str]] = field(default_factory=list)  # (document id, quote)
    turns: int = 0  # model calls
    input_tokens: int = 0
    sent_back: int = 0  # times the loop did not accept DONE
    outcome: str = "turn limit"  # or "done"


class Toolbox:
    """The tools of every server in one list. The model never learns which server has which."""

    def __init__(self, servers: list[Client]) -> None:
        self.specs: list[ToolSpec] = []
        self.owner: dict[str, Client] = {}
        for server in servers:
            for spec in server.tools():
                self.specs.append(spec)
                self.owner[spec.name] = server

    def call(self, name: str, arguments: dict[str, Any]) -> tuple[str, bool]:
        if name not in self.owner:
            return f"There is no tool '{name}'. Tools: {', '.join(self.owner)}.", True
        return self.owner[name].call(name, arguments)


# region: guard_messages
REPEATED = (
    "You already made this exact call, and the result is the same. Search with different "
    "keywords, open another document, or write DONE if the archive has no answer."
)
NOT_YET = (
    "A reader who has only your saved notes cannot answer the question yet. Search for what is "
    "missing. If a note or a document names a person or a thing, search for that name. If the "
    "archive has nothing more, write DONE again."
)
# endregion


# region: first_call
def first_call(completion: Completion) -> ToolCall | None:
    """Only the first call of a reply. The rest were written before any result was known."""
    if not completion.tool_calls:
        return None
    call = completion.tool_calls[0]
    broken = call.arguments.get(INVALID_ARGUMENTS_KEY)
    if broken is None:
        return call
    try:  # several calls glued together: the first one is often fine on its own
        found, _ = json.JSONDecoder().raw_decode(broken[broken.index("{") :])
        return ToolCall(call.id, found["name"], found["arguments"])
    except (ValueError, KeyError, TypeError):
        return call


# endregion


# region: loop
def research(
    llm: LLM,
    tools: Toolbox,
    question: str,
    enough: Callable[[Research], bool],
    *,
    max_turns: int = 16,
    guard: bool = True,
    on_step: Callable[[Step], None] = lambda step: None,
) -> Research:
    """Let the model call tools until its notes are ``enough``, or until its turns run out."""
    messages = [Message.system(SYSTEM), Message.user(f"Question: {question}")]
    run = Research(question)
    while run.turns < max_turns:
        reply = llm.chat(messages, tools=tools.specs, max_tokens=400)
        run.turns += 1
        run.input_tokens += reply.usage.input_tokens
        calls = list(reply.tool_calls)
        if guard and calls:
            calls = [first_call(reply)]
        messages.append(Message.assistant(reply.text, calls))
        for call in calls:
            result, status = run_call(tools, run, call, guard)
            messages.append(Message.tool(call.id, result))
            run.steps.append(Step(run.turns, call.name, call.arguments, result, status))
            on_step(run.steps[-1])
        if not calls:
            if guard and run.sent_back < 2 and not enough(run):
                run.sent_back += 1
                messages.append(Message.user(NOT_YET))
                continue
            run.outcome = "done"
            break
    return run


# endregion


def run_call(tools: Toolbox, run: Research, call: ToolCall, guard: bool) -> tuple[str, str]:
    """Run one call, or refuse it when it repeats an earlier one. Returns (result, status)."""
    if guard and any((s.tool, s.arguments) == (call.name, call.arguments) for s in run.steps):
        return REPEATED, "repeat"
    result, failed = tools.call(call.name, call.arguments)
    if saved := re.fullmatch(r"Saved as note \d+, from (.+)\.", result):
        run.notes.append((saved[1], call.arguments["quote"]))
    return result, "error" if failed else "ok"
