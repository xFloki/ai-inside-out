"""Memory: what an agent keeps when the conversation no longer fits.

A model remembers nothing between calls. Everything it "knows" about a conversation is
the list of messages you send, and that list has a size limit: the context window. This
file has the two kinds of memory an agent builds on top of that fact.

- Short-term memory is the context itself. A policy decides what stays when it is full:
  nothing special (and the call fails), a sliding window, clearing old tool results, or
  compaction (the model writes a summary that replaces the old messages).
- Long-term memory is a file. The agent writes notes to it with a tool, and the next
  session starts with those notes in its system prompt.

Run the demo from the repository root (no model needed, the replies are scripted):

    uv run python -m lessons.m08_agents.l03_memory.memory
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

from lessons.common.llm import LLM, Message, ScriptedLLM, ToolCall, ToolSpec, estimate_tokens
from lessons.m08_agents.l03_memory.task import READ_FILE, SYSTEM_PROMPT, USER_TURNS, read_file

Size = Callable[[Sequence[Message]], int]  # how many tokens a list of messages takes
Policy = Callable[[list[Message]], list[Message]]  # the context before a call -> what to send

CLEARED = "[cleared to save space]"
SUMMARY_HEADER = "Summary of the conversation so far:"
SUMMARY_PROMPT = (
    "You compress conversations. Write a short summary of the conversation below for an "
    "assistant that will continue it and cannot see it. Use a bulleted list with: who the "
    "user is; every fact, number and requirement the user stated about themselves; what "
    "has been answered so far, with the numbers. Do not add anything that is not in the "
    "conversation."
)


class ContextOverflowError(RuntimeError):
    """The messages do not fit in the context window. A real API answers this with an error."""


def estimate_size(messages: Sequence[Message]) -> int:
    """A rough size for tests and the demo. Real code asks the model's own tokenizer."""
    return sum(estimate_tokens(m.content) + 4 for m in messages)


# region: turns
def split_turns(context: Sequence[Message]) -> tuple[list[Message], list[list[Message]]]:
    """Split a context into its system messages and its turns.

    A turn starts at a user message and holds everything up to the next one: the question,
    the assistant's tool calls, the tool results, the answer. Policies drop or keep whole
    turns, because a tool result without the call that asked for it confuses the model
    (and most APIs reject it).
    """
    head = [m for m in context if m.role == "system"]
    turns: list[list[Message]] = []
    for message in context:
        if message.role == "system":
            continue
        if message.role == "user" or not turns:
            turns.append([])
        turns[-1].append(message)
    return head, turns


def join(head: list[Message], turns: list[list[Message]]) -> list[Message]:
    return head + [message for turn in turns for message in turn]


# endregion


# region: policies
def keep_everything(context: list[Message], *, size: Size, limit: int) -> list[Message]:
    """No memory management: send it all. Works until the day it does not fit."""
    return context


# region: sliding_window
def sliding_window(context: list[Message], *, size: Size, limit: int) -> list[Message]:
    """Forget the oldest turns until the rest fits. Cheap, and blind to what matters."""
    head, turns = split_turns(context)
    while len(turns) > 1 and size(join(head, turns)) > limit:
        turns = turns[1:]
    return join(head, turns)


# endregion


# region: clear_tool_results
def clear_tool_results(context: list[Message], *, size: Size, limit: int) -> list[Message]:
    """Blank the oldest tool results until the rest fits. Keeps every question and answer.

    Tool results are usually the bulk of an agent's context, and the agent can get them
    back by calling the tool again. Results of the turn in progress are never cleared.
    """
    head, turns = split_turns(context)
    context = join(head, turns)
    protected = len(context) - len(turns[-1]) if turns else len(context)
    for index in range(protected):
        if size(context) <= limit:
            break
        message = context[index]
        if message.role == "tool" and message.content != CLEARED:
            context = [*context[:index], replace(message, content=CLEARED), *context[index + 1 :]]
    return context


# endregion


# region: compact
def compact(context: list[Message], *, size: Size, limit: int, llm: LLM) -> list[Message]:
    """Replace everything but the turn in progress with a summary the model writes.

    Costs one extra model call each time, and the summary is only as good as its prompt:
    whatever the summary leaves out is gone.
    """
    if size(context) <= limit:
        return context
    head, turns = split_turns(context)
    old = [message for turn in turns[:-1] for message in turn]
    if not old:
        return context
    summary = llm.complete(render(old), system=SUMMARY_PROMPT, max_tokens=220)
    note = Message.user(f"{SUMMARY_HEADER}\n{summary.strip()}")
    return [*head, note, *turns[-1]]


# endregion


def render(messages: Sequence[Message]) -> str:
    """A transcript as plain text, for the model that writes the summary."""
    lines: list[str] = []
    for message in messages:
        if message.role == "tool":
            lines.append(f"Tool result: {message.content}")
        elif message.role == "assistant":
            calls = [f"{c.name}({c.arguments})" for c in message.tool_calls]
            lines.append(f"Assistant: {message.content}{' '.join(calls)}")
        else:
            lines.append(f"User: {message.content}")
    return "\n".join(lines)


# endregion


# region: session
@dataclass
class Session:
    """One conversation: the full transcript, and the context that is actually sent.

    ``transcript`` only grows. ``context`` is what the policy leaves of it, and it is the
    only thing the model ever sees. ``calls`` keeps what was sent on each model call.
    """

    llm: LLM
    policy: Policy
    system: str
    tools: dict[str, tuple[ToolSpec, Callable[..., str]]] = field(default_factory=dict)
    transcript: list[Message] = field(default_factory=list)
    context: list[Message] = field(default_factory=list)
    calls: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.context = [Message.system(self.system)]

    def add(self, message: Message) -> None:
        self.transcript.append(message)
        self.context.append(message)

    # region: ask
    def ask(self, text: str, *, max_calls: int = 4, max_tokens: int = 120) -> str:
        """One user turn: call the model, run the tools it asks for, until it answers."""
        self.add(Message.user(text))
        specs = [spec for spec, _ in self.tools.values()]
        for _ in range(max_calls):
            self.context = self.policy(self.context)  # memory management happens here
            completion = self.llm.chat(self.context, tools=specs, max_tokens=max_tokens)
            self.calls.append({"sent": list(self.context), "completion": completion})
            calls = self.number(completion.tool_calls)
            self.add(Message.assistant(completion.text, calls))
            if not calls:
                return completion.text
            for call in calls:
                self.add(Message.tool(call.id, self.run_tool(call)))
        return ""

    # endregion

    def number(self, calls: Sequence[ToolCall]) -> list[ToolCall]:
        """Give each call an id that is unique in this session: a result finds its call by id.

        An API does this for you. A local model's parser starts again at call_1 on every reply.
        """
        done = sum(len(message.tool_calls) for message in self.transcript)
        return [replace(call, id=f"call_{done + n}") for n, call in enumerate(calls, start=1)]

    def run_tool(self, call: ToolCall) -> str:
        if call.name not in self.tools:
            return f"Error: unknown tool {call.name!r}"
        try:
            return self.tools[call.name][1](**call.arguments)
        except TypeError as error:
            return f"Error: {error}"


# endregion


# region: memory_file
REMEMBER = ToolSpec(
    name="remember",
    description=(
        "Save a note that future conversations will see. Use it when the user states a "
        "lasting fact about themselves or asks you to remember something."
    ),
    parameters={
        "type": "object",
        "properties": {"note": {"type": "string", "description": "One self-contained sentence."}},
        "required": ["note"],
    },
)


# region: memory_file_class
class MemoryFile:
    """Long-term memory at its simplest: a Markdown file with one note per line."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def read(self) -> str:
        return self.path.read_text(encoding="utf-8") if self.path.exists() else ""

    def remember(self, note: str) -> str:
        with self.path.open("a", encoding="utf-8") as file:
            file.write(f"- {note.strip()}\n")
        return "Saved."

    def system_prompt(self, base: str) -> str:
        """The next session starts here: the base prompt plus everything remembered."""
        notes = self.read()
        if not notes:
            return base
        return f"{base}\n\nNotes you saved in earlier conversations:\n{notes}"


# endregion


# endregion


# region: fit
def fitted(policy: Callable[..., list[Message]], *, size: Size, limit: int, **extra) -> Policy:
    """Bind a policy to a window. If its result still does not fit, the call fails.

    ``limit`` is the context window minus the room you reserve for the reply.
    """

    def fit(context: list[Message]) -> list[Message]:
        context = policy(context, size=size, limit=limit, **extra)
        if size(context) > limit:
            raise ContextOverflowError(f"{size(context)} tokens do not fit in {limit}")
        return context

    return fit


# endregion


def main() -> None:
    limit = 290  # a tiny window, in estimated tokens, so the demo overflows quickly
    paths = ["prices.json", "orders/march.csv", "orders/april.csv"]

    def script() -> ScriptedLLM:
        replies: list = []
        for index, path in enumerate(paths, start=1):
            call = ToolCall(id=f"call_{index}", name="read_file", arguments={"path": path})
            replies += [Message.assistant(tool_calls=[call]), f"(answer {index})"]
        return ScriptedLLM(replies)

    print(f"window: {limit} estimated tokens\n")
    policies = {"keep_everything": keep_everything, "sliding_window": sliding_window}
    policies["clear_tool_results"] = clear_tool_results
    for name, policy in policies.items():
        fit = fitted(policy, size=estimate_size, limit=limit)
        session = Session(script(), fit, SYSTEM_PROMPT, {"read_file": (READ_FILE, read_file)})
        try:
            for text in USER_TURNS[: len(paths)]:
                session.ask(text)
            kept = sum(m in session.context for m in session.transcript)
            sent = estimate_size(session.calls[-1]["sent"])
            first = "yes" if session.transcript[0] in session.context else "no"
            print(
                f"{name:<20} last call sent {sent:>3} tokens, kept {kept} of "
                f"{len(session.transcript)} messages intact, first user message kept: {first}"
            )
        except ContextOverflowError as error:
            print(f"{name:<20} failed on call {len(session.calls) + 1}: {error}")


if __name__ == "__main__":
    main()
