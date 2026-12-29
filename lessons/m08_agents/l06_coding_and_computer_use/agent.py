"""The agent loop, small enough to read in one sitting.

The same function drives both agents of this lesson. Give it files and a test
runner as tools and it is a coding agent (``coding_agent.py``). Give it a
screenshot, a mouse and a keyboard and it is a computer-use agent
(``computer_use.py``). The loop does not change: the model reads everything so
far, asks for one action, your code performs it, and the result goes back in.

Every step is logged with the size of the context after it, because the page
replays the run step by step.
"""

from __future__ import annotations

import inspect
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from lessons.common.llm import (
    INVALID_ARGUMENTS_KEY,
    LLM,
    Message,
    ToolCall,
    ToolSpec,
    estimate_tokens,
)


class ToolError(Exception):
    """A tool refusing a call. The loop hands the message to the model instead of crashing."""


@dataclass(frozen=True)
class Tool:
    """What the model sees (``spec``) and what your code runs (``run``)."""

    spec: ToolSpec
    run: Callable[..., str]


@dataclass(frozen=True)
class Step:
    """One line of the run's log."""

    index: int  # position in the log, from 1
    call: int  # which model call it belongs to, from 1
    kind: str  # "thought", "tool_call", "tool_result" or "answer"
    text: str = ""  # the thought, the tool's result or the final answer
    tool: str | None = None
    arguments: dict | None = None
    context_tokens: int = 0  # estimated size of the conversation after this step


@dataclass(frozen=True)
class Run:
    steps: list[Step]
    messages: list[Message]
    answer: str | None  # None if the loop hit ``max_steps`` before the model finished
    model_calls: int


def context_tokens(messages: Sequence[Message]) -> int:
    """Estimated tokens the model reads on its next call (messages only, not tool definitions)."""
    total = 0
    for message in messages:
        total += estimate_tokens(message.content)
        for call in message.tool_calls:
            total += estimate_tokens(call.name) + estimate_tokens(json.dumps(call.arguments))
    return total


# region: loop
def run_agent(
    llm: LLM, system: str, task: str, tools: dict[str, Tool], *, max_steps: int = 12
) -> Run:
    """Let the model work on ``task`` with ``tools`` until it answers or runs out of steps."""
    messages = [Message.system(system), Message.user(task)]
    steps: list[Step] = []

    def log(call: int, kind: str, text: str = "", tool: str | None = None, arguments=None) -> None:
        steps.append(
            Step(len(steps) + 1, call, kind, text, tool, arguments, context_tokens(messages))
        )

    specs = [tool.spec for tool in tools.values()]
    for n in range(1, max_steps + 1):
        reply = llm.chat(messages, tools=specs)  # the model reads everything so far
        messages.append(reply.message)
        if not reply.tool_calls:  # no action requested: it is done
            log(n, "answer", reply.text)
            return Run(steps, messages, reply.text, n)
        if reply.text:
            log(n, "thought", reply.text)
        for call in reply.tool_calls:
            log(n, "tool_call", tool=call.name, arguments=call.arguments)
            result = call_tool(tools, call)  # your code acts on the world
            messages.append(Message.tool(call.id, result))  # and the result goes back in
            log(n, "tool_result", result, tool=call.name)
    return Run(steps, messages, None, max_steps)


# endregion


# region: call_tool
def call_tool(tools: dict[str, Tool], call: ToolCall) -> str:
    """Run one tool call. Every failure comes back as text the model can read and react to."""
    tool = tools.get(call.name)
    if tool is None:
        return f"Error: there is no tool named {call.name!r}. Tools: {', '.join(tools)}."
    if INVALID_ARGUMENTS_KEY in call.arguments:
        return "Error: the arguments were not valid JSON. Send the call again."
    try:
        inspect.signature(tool.run).bind(**call.arguments)
    except TypeError as error:
        return f"Error: wrong arguments for {call.name}: {error}."
    try:
        return tool.run(**call.arguments)
    except ToolError as error:
        return f"Error: {error}"


# endregion
