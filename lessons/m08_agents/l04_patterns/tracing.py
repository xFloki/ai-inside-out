"""Record what a workflow does: every model call, the box of the diagram it belongs to, and when.

Wrap any model in :class:`TracingLLM` and run a pattern from ``patterns.py`` on it.
Afterwards ``llm.events`` holds one :class:`Event` per model call and per decision
taken in code, which is what the page draws.

The clock is **simulated**, so that the numbers are the same on every machine: a call
takes ``BASE_SECONDS + SECONDS_PER_TOKEN * output_tokens``. Calls made one after
another add up. Calls made inside ``parallel(llm)`` start together, and the group ends
when its slowest call ends.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from typing import Any

from lessons.common.llm import LLM, Completion, Message

#: Simulated wait before a reply starts, in seconds.
BASE_SECONDS = 0.4
#: Simulated generation speed: 0.02 s per output token is 50 tokens per second.
SECONDS_PER_TOKEN = 0.02


@dataclass(frozen=True)
class Event:
    """One thing that happened: a model call (``kind == "llm"``) or a decision in code."""

    node: str
    kind: str
    prompt: str = ""
    reply: str = ""
    note: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    t_start: float = 0.0
    t_end: float = 0.0
    group: int | None = None


# region: tracer
class TracingLLM(LLM):
    """A model that behaves like ``inner`` and writes down every call it receives."""

    def __init__(self, inner: LLM) -> None:
        self.inner = inner
        self.model = inner.model
        self.events: list[Event] = []
        self.clock = 0.0  # simulated seconds since the workflow started
        self._node = "llm"
        self._group: int | None = None
        self._groups = 0
        self._group_end = 0.0

    def chat(self, messages: Sequence[Message], **options: Any) -> Completion:
        completion = self.inner.chat(messages, **options)
        usage = completion.usage
        start = self.clock  # inside a parallel group the clock stands still
        end = start + BASE_SECONDS + SECONDS_PER_TOKEN * usage.output_tokens
        if self._group is None:
            self.clock = end
        else:
            self._group_end = max(self._group_end, end)
        self.events.append(
            Event(
                node=self._node,
                kind="llm",
                prompt=messages[-1].content,
                reply=completion.text,
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                t_start=start,
                t_end=end,
                group=self._group,
            )
        )
        return completion

    # endregion

    @contextmanager
    def at(self, node: str) -> Iterator[None]:
        """Calls made inside this block belong to the box ``node``."""
        previous, self._node = self._node, node
        try:
            yield
        finally:
            self._node = previous

    @contextmanager
    def parallel(self) -> Iterator[None]:
        """Calls made inside this block start at the same simulated moment."""
        self._groups += 1
        self._group, self._group_end = self._groups, self.clock
        try:
            yield
        finally:
            self.clock, self._group = self._group_end, None

    def note(self, node: str, text: str) -> None:
        """Record a decision taken by code. It costs no tokens and no time."""
        self.events.append(
            Event(node=node, kind="code", note=text, t_start=self.clock, t_end=self.clock)
        )


# The three helpers the patterns use. On a plain model they do nothing extra, so the
# patterns run unchanged on any backend; on a TracingLLM they label what happens.


def ask(llm: LLM, node: str, prompt: str) -> str:
    """One model call: send ``prompt``, return the text of the reply. ``node`` names its box."""
    if isinstance(llm, TracingLLM):
        with llm.at(node):
            return llm.complete(prompt)
    return llm.complete(prompt)


def note(llm: LLM, node: str, text: str) -> None:
    """Write down a decision taken in code (a gate, a dispatch, a tally)."""
    if isinstance(llm, TracingLLM):
        llm.note(node, text)


def parallel(llm: LLM):
    """Mark a block of calls that do not depend on each other and could run at once."""
    return llm.parallel() if isinstance(llm, TracingLLM) else nullcontext()


@dataclass(frozen=True)
class Summary:
    """What a run cost."""

    calls: int
    input_tokens: int
    output_tokens: int
    seconds: float

    @property
    def tokens(self) -> int:
        return self.input_tokens + self.output_tokens


def summarize(events: Sequence[Event]) -> Summary:
    """Count the model calls, the tokens and the simulated seconds of a run."""
    calls = [event for event in events if event.kind == "llm"]
    return Summary(
        calls=len(calls),
        input_tokens=sum(event.input_tokens for event in calls),
        output_tokens=sum(event.output_tokens for event in calls),
        seconds=max((event.t_end for event in events), default=0.0),
    )
