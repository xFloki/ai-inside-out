"""A tracer in thirty lines: named, nested, timed operations with notes attached.

Each `with tracer.span(...)` records when the block started and ended, which span it ran
inside, and any attributes the code adds on the way.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from typing import Any


# region: tracer
@dataclass
class Span:
    id: int
    parent: int | None
    name: str
    start: float  # seconds since the trace began
    end: float = 0.0
    status: str = "ok"
    attributes: dict[str, Any] = field(default_factory=dict)


class Tracer:
    def __init__(self, clock=time.perf_counter):
        self.clock = clock
        self.zero = clock()
        self.spans: list[Span] = []
        self.open: list[Span] = []  # where we are now

    @contextmanager
    def span(self, name: str, **attributes) -> Iterator[Span]:
        parent = self.open[-1].id if self.open else None
        start = self.clock() - self.zero
        span = Span(len(self.spans), parent, name, start)
        span.attributes.update(attributes)
        self.spans.append(span)
        self.open.append(span)
        try:
            yield span
        except Exception as error:
            span.status = f"error: {error}"
            raise
        finally:
            span.end = self.clock() - self.zero
            self.open.pop()


# endregion


def to_dicts(spans: list[Span]) -> list[dict[str, Any]]:
    return [asdict(span) for span in spans]


def self_time(span: Span, spans: list[Span]) -> float:
    """Time spent in the span itself, without its children."""
    children = sum(s.end - s.start for s in spans if s.parent == span.id)
    return span.end - span.start - children


def print_waterfall(spans: list[Span], width: int = 40) -> None:
    """The trace as text: one bar per span, placed on the clock of the whole request."""
    total = max(s.end for s in spans)
    depth = {None: -1}
    for span in spans:
        depth[span.id] = depth[span.parent] + 1
        left = round(width * span.start / total)
        length = max(1, round(width * (span.end - span.start) / total))
        bar = " " * min(left, width - 1) + "#" * length
        name = "  " * depth[span.id] + span.name
        print(f"{name:<18} |{bar:<{width}}| {1000 * (span.end - span.start):7.0f} ms")
