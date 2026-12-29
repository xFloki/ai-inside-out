"""Multi-agent systems: an agent loop, a trace, and a tool that starts another agent.

A subagent is nothing more than a second run of the same loop with a fresh list of
messages. This file has the three parts the lesson needs:

* ``Trace`` writes down every model call, tool call, delegation and return, with
  token counts and a simulated clock, so that two ways of organizing the same work
  can be compared with numbers.
* ``run_agent`` is the agent loop: call the model, run the tools it asks for, repeat.
* ``make_delegate`` builds the ``delegate`` tool. Its implementation is ``run_agent``.

The tasks, the scripted model and the demo are in ``tasks.py``:

    uv run python -m lessons.m08_agents.l05_multi_agent.tasks
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from lessons.common.llm import LLM, Message, ToolCall, ToolSpec, estimate_tokens

# The clock is simulated, so that runs are reproducible and the lesson needs no real model.
# A model call takes a fixed start-up time plus a time per token it writes (50 tokens per
# second here). Reading the input is treated as free, which flatters long contexts a little.
SECONDS_PER_CALL = 0.5
SECONDS_PER_OUTPUT_TOKEN = 0.02


# region: tokens
def count_tokens(messages: Sequence[Message]) -> int:
    """Size of a context in tokens (about four characters per token; an estimate)."""
    total = 0
    for message in messages:
        total += estimate_tokens(message.content)
        total += sum(estimate_tokens(json.dumps(call.arguments)) for call in message.tool_calls)
    return total


def model_seconds(output_tokens: int) -> float:
    """Simulated duration of one model call."""
    return SECONDS_PER_CALL + SECONDS_PER_OUTPUT_TOKEN * output_tokens


# endregion


@dataclass
class Event:
    """One thing that happened in a run. Times are simulated seconds since the start.

    ``context_tokens`` is the size of the context this event changed: the agent's own
    for ``model`` and ``tool``, the new subagent's for ``delegate``, and the receiving
    agent's for ``return``.
    """

    kind: str  # "model" | "tool" | "delegate" | "return"
    agent: str  # who acts: the caller, or the sender of a delegation or a return
    t_start: float
    t_end: float
    text: str
    to: str | None = None  # the receiver of a delegation or a return
    input_tokens: int = 0  # model calls only: the whole context, sent again
    output_tokens: int = 0  # model calls only: what the model wrote
    message_tokens: int = 0  # size of the message this event added to a context
    context_tokens: int = 0


def describe(message: Message) -> str:
    """A model reply as one line of text: what it said, or which tools it called."""
    if not message.tool_calls:
        return message.content
    calls = [f"{call.name}({json.dumps(call.arguments)})" for call in message.tool_calls]
    return " ".join([message.content, *calls]).strip()


class Trace:
    """The record of a run: a list of events, written by the loop and by ``delegate``."""

    def __init__(self) -> None:
        self.events: list[Event] = []

    def model(self, agent: str, start: float, sent: int, reply: Message, context: int) -> float:
        """Record one model call and return the time it finished."""
        written = count_tokens([reply])
        end = start + model_seconds(written)
        self.events.append(
            Event(
                "model", agent, start, end, describe(reply), None, sent, written, written, context
            )
        )
        return end

    def delegate(self, lead: str, worker: str, at: float, brief: str, context: int) -> None:
        tokens = estimate_tokens(brief)
        self.events.append(
            Event(
                "delegate",
                lead,
                at,
                at,
                brief,
                worker,
                message_tokens=tokens,
                context_tokens=context,
            )
        )

    def result(
        self, agent: str, call: ToolCall, result: str, start: float, end: float, context: int
    ) -> None:
        """Record a tool result landing in ``agent``'s context."""
        tokens = estimate_tokens(result)
        if call.name == "delegate":  # the result is a subagent's final message
            worker = call.arguments["name"]
            event = Event("return", worker, end, end, result, agent, 0, 0, tokens, context)
        else:
            text = f"{call.name}({json.dumps(call.arguments)}) -> {result}"
            event = Event("tool", agent, start, end, text, None, 0, 0, tokens, context)
        self.events.append(event)

    def agents(self) -> list[str]:
        """Agent names in order of first appearance. The first one is the lead."""
        names: list[str] = []
        for event in self.events:
            for name in (event.agent, event.to):
                if name is not None and name not in names:
                    names.append(name)
        return names


@dataclass(frozen=True)
class Tool:
    """A tool an agent can call. ``run(arguments, start)`` returns the result and the
    simulated time it arrives, so a slow tool, or a whole subagent, takes time on the clock."""

    spec: ToolSpec
    run: Callable[[dict[str, Any], float], tuple[str, float]]


def timed_tool(spec: ToolSpec, function: Callable[..., str], seconds: float) -> Tool:
    """Wrap a plain function as a tool that takes ``seconds`` on the simulated clock."""
    return Tool(spec, lambda arguments, start: (function(**arguments), start + seconds))


# region: agent_loop
def run_agent(
    llm: LLM,
    name: str,
    system: str,
    task: str,
    tools: Mapping[str, Tool],
    trace: Trace,
    start: float = 0.0,
    max_turns: int = 12,
) -> tuple[str, float]:
    """Run one agent to the end. Returns its final text and the time it finished."""
    # A fresh context: the system prompt and the task, nothing else.
    messages = [Message.system(system), Message.user(task)]
    now = start
    for _ in range(max_turns):
        sent = count_tokens(messages)  # every call sends the whole context again
        reply = llm.chat(messages, tools=[tool.spec for tool in tools.values()]).message
        messages.append(reply)
        now = trace.model(name, now, sent, reply, count_tokens(messages))
        if not reply.tool_calls:
            return reply.content, now  # no tool call: this is the answer
        # The calls of one turn start together, so they overlap on the clock.
        results = []
        for call in reply.tool_calls:
            result, end = tools[call.name].run(call.arguments, now)
            results.append((call, result, end))
        results.sort(key=lambda r: r[2])  # in order of arrival
        for call, result, end in results:
            messages.append(Message.tool(call.id, result))
            trace.result(name, call, result, now, end, count_tokens(messages))
        now = max(end for _, _, end in results)  # wait for the slowest one
    raise RuntimeError(f"Agent {name!r} did not finish in {max_turns} turns.")


# endregion

# The four things a brief needs, after Anthropic's write-up of their research system, plus
# an optional "context" field for anything the lead knows that the subagent cannot see.
BRIEF_FIELDS = ("objective", "output_format", "tools", "boundaries", "context")

DELEGATE = ToolSpec(
    "delegate",
    "Start a subagent with a fresh context. It sees only this brief and returns one message.",
    {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Short name for the subagent."},
            "objective": {"type": "string", "description": "What to find out or produce."},
            "output_format": {"type": "string", "description": "Exactly what to send back."},
            "tools": {"type": "string", "description": "Which tools and sources to use."},
            "boundaries": {"type": "string", "description": "What is out of scope."},
            "context": {"type": "string", "description": "Anything else it must know."},
        },
        "required": ["name", "objective", "output_format", "tools", "boundaries"],
    },
)


def render_brief(brief: Mapping[str, Any]) -> str:
    """The brief as the text the subagent receives as its task."""
    labels = {"output_format": "Output format"}
    lines = [
        f"{labels.get(key, key.capitalize())}: {brief[key]}"
        for key in BRIEF_FIELDS
        if brief.get(key)
    ]
    return "\n".join(lines)


# region: delegate
def make_delegate(
    llm: LLM, system: str, tools: Mapping[str, Tool], trace: Trace, lead: str = "lead"
) -> Tool:
    """The ``delegate`` tool: a tool whose implementation is another agent."""

    def delegate(brief: dict[str, Any], start: float) -> tuple[str, float]:
        worker, task = brief["name"], render_brief(brief)
        first_context = count_tokens([Message.system(system), Message.user(task)])
        trace.delegate(lead, worker, start, task, first_context)
        # The subagent starts from its system prompt and the brief. It never sees the
        # lead's messages, and the lead never sees the subagent's: only `summary` returns.
        summary, end = run_agent(llm, worker, system, task, tools, trace, start)
        return summary, end

    return Tool(DELEGATE, delegate)


# endregion


@dataclass
class Summary:
    """The numbers that compare two runs of the same task."""

    model_calls: int
    total_tokens: int  # input + output over every model call, without prompt caching
    lead_peak_context: int  # the largest the lead's context ever got
    seconds: float  # simulated wall-clock time
    per_agent: dict[str, dict[str, int]] = field(default_factory=dict)


# region: summarize
def summarize(trace: Trace) -> Summary:
    """Add up a trace: calls, tokens paid, the lead's peak context and wall-clock time."""
    lead = trace.agents()[0]
    per_agent = {
        name: {"model_calls": 0, "tokens": 0, "peak_context": 0} for name in trace.agents()
    }
    for event in trace.events:
        if event.kind == "model":
            per_agent[event.agent]["model_calls"] += 1
            per_agent[event.agent]["tokens"] += event.input_tokens + event.output_tokens
        # A delegation creates the subagent's context and a return lands in the receiver's.
        owner = event.to if event.kind in ("delegate", "return") else event.agent
        per_agent[owner]["peak_context"] = max(
            per_agent[owner]["peak_context"], event.context_tokens
        )
    return Summary(
        model_calls=sum(stats["model_calls"] for stats in per_agent.values()),
        total_tokens=sum(stats["tokens"] for stats in per_agent.values()),
        lead_peak_context=per_agent[lead]["peak_context"],
        seconds=max(event.t_end for event in trace.events),
        per_agent=per_agent,
    )


# endregion
