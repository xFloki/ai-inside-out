"""Turn a JSON Schema into a state machine that reads one character at a time.

Constrained decoding needs one question answered at every step: "if the output so
far is followed by this text, can it still become valid?". A state machine answers
it with a table lookup. Each state is a position in the document, and each edge
says which character may come next and where it leads:

    machine = compile_schema({"type": "object", "properties": {"urgent": {"type": "boolean"}}})
    state = machine.walk(machine.start, '{"urgent": t')   # a state id: so far, so good
    machine.walk(state, "x")                              # None: no edge for "x" here

This file supports the part of JSON Schema that fits a finite machine: objects with
a fixed list of properties (all required, in order), string enums, booleans,
integers, null, free strings with a maximum length, and unions of those. Lists
with a maximum length fit too (that is the exercise). Recursive formats, where a
value can contain another of its own kind to any depth, need a stack as well (a
pushdown automaton), which is what production engines add.

Run the demo from the repository root:

    uv run python -m lessons.m06_working_with_llms.l02_structured_output.grammar
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

DIGITS = "0123456789"
MAX_INTEGER_DIGITS = 9
DEFAULT_MAX_STRING = 80


# region: machine
@dataclass
class Machine:
    """A deterministic state machine over characters.

    ``edges[s]`` maps a character to the next state. ``free_text[s]``, when set, is
    where any ordinary character leads (used inside free strings, where almost
    everything is allowed). ``labels[s]`` says in words where in the document state
    ``s`` is, for display only.
    """

    edges: list[dict[str, int]] = field(default_factory=list)
    free_text: list[int | None] = field(default_factory=list)
    labels: list[str] = field(default_factory=list)
    start: int = 0
    accept: int = 0

    def new_state(self, label: str) -> int:
        self.edges.append({})
        self.free_text.append(None)
        self.labels.append(label)
        return len(self.edges) - 1

    def step(self, state: int, char: str) -> int | None:
        """Follow one character. ``None`` means the character is not allowed here."""
        target = self.edges[state].get(char)
        if target is None and self.free_text[state] is not None and is_plain(char):
            target = self.free_text[state]
        return target

    def walk(self, state: int, text: str) -> int | None:
        """Follow every character of ``text``. ``None`` as soon as one is not allowed."""
        for char in text:
            next_state = self.step(state, char)
            if next_state is None:
                return None
            state = next_state
        return state

    def accepts(self, text: str) -> bool:
        return self.walk(self.start, text) == self.accept


def is_plain(char: str) -> bool:
    """Characters a free string may hold here: no quote, no backslash, no control codes."""
    return char not in '"\\' and char.isprintable()


# endregion


# Every builder below receives ``then``, the state to continue in once its part of the
# document is complete, and returns the state where its part begins. The machine is
# therefore built back to front: the closing brace first, the opening brace last.


def _literal(machine: Machine, text: str, then: int, label: str) -> int:
    """A fixed run of characters, such as ``, "urgent": ``."""
    state = then
    for char in reversed(text):
        before = machine.new_state(label)
        machine.edges[before][char] = state
        state = before
    return state


# region: choices
def _one_of(machine: Machine, options: list[str], then: int, label: str) -> int:
    """One of several fixed texts, stored as a trie so shared prefixes share states."""
    start = machine.new_state(label)
    for option in options:
        state = start
        for char in option[:-1]:
            if char not in machine.edges[state]:
                machine.edges[state][char] = machine.new_state(label)
            state = machine.edges[state][char]
        machine.edges[state][option[-1]] = then
    return start


def _integer(machine: Machine, then: int, label: str) -> int:
    """``0``, or a digit from 1 to 9 followed by more digits.

    Nothing marks the end of a number: it ends when the next part of the document
    begins. So every state where the number may stop also gets a copy of the edges
    of ``then``.
    """
    start = machine.new_state(label)
    zero = machine.new_state(label)
    machine.edges[zero].update(machine.edges[then])
    machine.edges[start]["0"] = zero

    state = start
    for position in range(MAX_INTEGER_DIGITS):
        digit_state = machine.new_state(label)
        machine.edges[digit_state].update(machine.edges[then])
        for digit in DIGITS[1:] if position == 0 else DIGITS:
            machine.edges[state][digit] = digit_state
        state = digit_state
    return start


def _string(machine: Machine, max_length: int, then: int, label: str) -> int:
    """An opening quote, up to ``max_length`` plain characters, a closing quote."""
    state = machine.new_state(label)  # full: only the closing quote is left
    machine.edges[state]['"'] = then
    for _ in range(max_length):
        before = machine.new_state(label)
        machine.edges[before]['"'] = then
        machine.free_text[before] = state
        state = before
    return _literal(machine, '"', state, label)


# endregion


def _describe(schema: dict[str, Any]) -> str:
    if "enum" in schema:
        return f"one of {len(schema['enum'])} values"
    kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
    names = {"string": "free text", "boolean": "true or false"}
    return " or ".join(names.get(kind, kind) for kind in kinds)


# region: compile
def _value(machine: Machine, schema: dict[str, Any], then: int, name: str) -> int:
    """Build the states for one JSON value and return the state where it begins."""
    label = f"{name}: {_describe(schema)}" if name else _describe(schema)
    if "enum" in schema:
        return _one_of(machine, [f'"{option}"' for option in schema["enum"]], then, label)

    kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
    starts = []
    for kind in kinds:
        if kind == "object":
            starts.append(_object(machine, schema, then))
        elif kind == "boolean":
            starts.append(_one_of(machine, ["true", "false"], then, label))
        elif kind == "null":
            starts.append(_literal(machine, "null", then, label))
        elif kind == "integer":
            starts.append(_integer(machine, then, label))
        elif kind == "string":
            max_length = schema.get("maxLength", DEFAULT_MAX_STRING)
            starts.append(_string(machine, max_length, then, label))
        else:
            raise ValueError(f"Unsupported schema type {kind!r}")
    if len(starts) == 1:
        return starts[0]

    # A union ("integer or null"): one state that offers the first character of each kind.
    union = machine.new_state(label)
    for start in starts:
        if machine.edges[union].keys() & machine.edges[start].keys():
            raise ValueError("The alternatives of a union must start with different characters")
        machine.edges[union].update(machine.edges[start])
    return union


def _object(machine: Machine, schema: dict[str, Any], then: int) -> int:
    """``{"key": value, "key": value}`` with every property, in the order of the schema."""
    properties = list(schema["properties"].items())
    state = _literal(machine, "}", then, "punctuation")
    for index, (name, value_schema) in reversed(list(enumerate(properties))):
        state = _value(machine, value_schema, state, name)
        opening = "{" if index == 0 else ", "
        state = _literal(machine, f'{opening}"{name}": ', state, "punctuation")
    return state


def compile_schema(schema: dict[str, Any]) -> Machine:
    """A state machine for the documents that fit the schema, in one fixed layout."""
    if schema.get("type") != "object":
        raise ValueError("The top level of the schema must be an object")
    machine = Machine()
    machine.accept = machine.new_state("done")
    machine.start = _value(machine, schema, machine.accept, "")
    return machine


# endregion


def allowed_characters(machine: Machine, state: int) -> str:
    """What may come next in ``state``, for display: the characters, or ``any text``."""
    chars = "".join(sorted(machine.edges[state]))
    if machine.free_text[state] is not None:
        return f"any text, or {chars}" if chars else "any text"
    return chars


# region: schema
TICKET_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "queue": {"enum": ["billing", "shipping", "technical", "account"]},
        "urgent": {"type": "boolean"},
        "order_id": {"type": ["integer", "null"]},
        "summary": {"type": "string", "maxLength": 60},
    },
}
# endregion


def main() -> None:
    machine = compile_schema(TICKET_SCHEMA)
    print(f"The ticket schema compiles to {len(machine.edges)} states.\n")
    text = '{"queue": "billing", "urgent": false, "order_id": 48213, "summary": "Charged twice"}'
    state = machine.start
    print("Reading a valid document, a few stops on the way:")
    for index, char in enumerate(text):
        if index in (0, 10, 12, 31, 50, 68):
            label, allowed = machine.labels[state], allowed_characters(machine, state)
            print(f"  after {text[:index]!r:>56}  [{label}] next: {allowed}")
        state = machine.step(state, char)
    print(f"  accepted: {state == machine.accept}\n")
    for bad in ('{"queue": "returns"', '{"queue": "billing", "urgent": "no"', "Sure! Here"):
        print(f"  {bad!r:40} still valid: {machine.walk(machine.start, bad) is not None}")


if __name__ == "__main__":
    main()
