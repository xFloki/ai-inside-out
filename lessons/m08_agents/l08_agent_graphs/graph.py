"""An agent graph engine from scratch: state, nodes, edges, checkpoints.

* **State** is a plain dictionary that every node can read.
* A **node** is a function: it takes the state and returns only the keys it changes.
* An **edge** says which node runs next. A conditional edge asks a function.
* A **checkpoint** is a copy of the state after a step, plus the nodes that run next.

The engine runs in steps. All nodes that are due run on the same copy of the state, their
updates are merged, the edges decide who is due next, and a checkpoint is saved. That is
the whole engine, and everything else (branches, loops, parallel nodes, pausing for a
person, resuming after a crash) falls out of it.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

State = dict[str, Any]
Node = Callable[[State], State]
Router = Callable[[State], str | list[str]]
END = "END"


@dataclass(frozen=True)
class Checkpoint:
    """Everything needed to continue: the state, and which nodes are due."""

    step: int
    state: State
    due: tuple[str, ...]
    ran: tuple[str, ...] = ()  # the nodes that produced this state


@dataclass
class Graph:
    start: str
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: dict[str, Router] = field(default_factory=dict)
    # How to merge a key that is not simply overwritten, e.g. {"notes": lambda old, new: old + new}
    reducers: dict[str, Callable[[Any, Any], Any]] = field(default_factory=dict)
    pause_before: set[str] = field(default_factory=set)

    def node(self, name: str, function: Node, then: str | list[str] | Router) -> None:
        """Add a node and its outgoing edge. ``then`` is a name, a list of names or a function."""
        self.nodes[name] = function
        self.edges[name] = then if callable(then) else lambda _state: then

    # region: step
    def step(self, checkpoint: Checkpoint) -> Checkpoint:
        """Run every node that is due, merge what they return, and find who is due next."""
        before = checkpoint.state
        updates = [self.nodes[name](deepcopy(before)) for name in checkpoint.due]  # same input

        state = dict(before)
        written: set[str] = set()
        for update in updates:
            for key, value in update.items():
                if key in self.reducers:
                    state[key] = self.reducers[key](state[key], value)
                elif key in written:
                    raise ValueError(f"Two nodes wrote {key!r} in one step. Give it a reducer.")
                else:
                    state[key] = value
                written.add(key)

        due: list[str] = []
        for name in checkpoint.due:
            target = self.edges[name](state)
            due += [target] if isinstance(target, str) else target
        nexts = tuple(dict.fromkeys(name for name in due if name != END))  # each node once
        return Checkpoint(checkpoint.step + 1, state, nexts, ran=checkpoint.due)

    # endregion

    # region: run
    def run(self, history: list[Checkpoint], *, max_steps: int = 25) -> str:
        """Continue from the last checkpoint. Returns "done" or "paused"; appends to history.

        Running a paused history again goes past the pause, so add the answer first (``edit``).
        """
        resuming = True  # the first step may be one we paused before
        for _ in range(max_steps):
            last = history[-1]
            if not last.due:
                return "done"
            if not resuming and self.pause_before & set(last.due):
                return "paused"
            history.append(self.step(last))  # if a node raises, history still ends at `last`
            resuming = False
        raise RuntimeError(
            f"Not finished after {max_steps} steps. Is there a loop without a limit?"
        )

    # endregion

    def begin(self, state: State) -> list[Checkpoint]:
        """A new history with one checkpoint: the input, and the first node due."""
        return [Checkpoint(0, deepcopy(state), (self.start,))]


# region: edit
def edit(history: Iterable[Checkpoint], step: int, **changes: Any) -> list[Checkpoint]:
    """A copy of the history up to ``step`` with some keys of the state replaced.

    This is how a person answers a pause, and how you go back and try another branch.
    """
    kept = [c for c in history if c.step <= step]
    last = kept[-1]
    kept[-1] = Checkpoint(last.step, {**last.state, **changes}, last.due, last.ran)
    return kept


# endregion
