"""Tool use: the from-scratch implementation.

A model cannot run code or look anything up. It can only write text. Tool use is a
convention built on top of that: you describe some functions to the model, the model
writes a structured request to call one, *your* program runs it, and the result goes
back into the conversation as one more message. This file builds that loop in four
small steps: describe a function, check the model's arguments, run the call, repeat.

Run the demo from the repository root:

    uv run python -m lessons.m06_working_with_llms.l04_tool_use.tool_use
    AIO_LLM=local uv run python -m lessons.m06_working_with_llms.l04_tool_use.tool_use
"""

from __future__ import annotations

import ast
import inspect
import json
import operator
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal, get_args, get_origin, get_type_hints

from lessons.common.llm import (
    INVALID_ARGUMENTS_KEY,
    LLM,
    Message,
    ScriptedLLM,
    ToolCall,
    ToolSpec,
    get_llm,
)

# ----------------------------------------------------------------- 1. describe a function

JSON_TYPES: dict[type, str] = {str: "string", int: "integer", float: "number", bool: "boolean"}


@dataclass(frozen=True)
class Tool:
    """A function the model may ask for: its description (``spec``) and the code (``run``)."""

    spec: ToolSpec
    run: Callable[..., Any]


# region: schema
def tool(function: Callable[..., Any]) -> Tool:
    """Turn a typed, documented Python function into a :class:`Tool`.

    The model never sees the code. It sees a name, the docstring, and a JSON Schema of
    the parameters built here from the type hints. A parameter with a default is optional.
    """
    hints = get_type_hints(function)
    properties: dict[str, Any] = {}
    required: list[str] = []
    for name, parameter in inspect.signature(function).parameters.items():
        hint = hints[name]
        if get_origin(hint) is Literal:  # Literal["a", "b"] becomes an enum of strings
            properties[name] = {"type": "string", "enum": list(get_args(hint))}
        else:
            properties[name] = {"type": JSON_TYPES[hint]}
        if parameter.default is inspect.Parameter.empty:
            required.append(name)
    parameters = {"type": "object", "properties": properties, "required": required}
    description = inspect.getdoc(function) or ""
    return Tool(ToolSpec(function.__name__, description, parameters), function)


# endregion

# ------------------------------------------------------------- 2. check the arguments

PYTHON_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
}


# region: validate
def validate_arguments(parameters: dict[str, Any], arguments: dict[str, Any]) -> list[str]:
    """Compare arguments written by a model with a tool's JSON Schema. Returns the problems.

    A model is asked to follow the schema, not forced to. Treat its arguments like any
    other input from outside your program: check them before you act on them.
    """
    if INVALID_ARGUMENTS_KEY in arguments:
        return [f"the arguments were not valid JSON: {arguments[INVALID_ARGUMENTS_KEY]}"]
    properties = parameters.get("properties", {})
    problems = [
        f"missing required argument '{name}'"
        for name in parameters.get("required", [])
        if name not in arguments
    ]
    for name, value in arguments.items():
        if name not in properties:
            problems.append(f"unexpected argument '{name}'")
            continue
        expected = properties[name]
        is_bool = isinstance(value, bool)  # in Python, True is also an int: keep them apart
        if not isinstance(value, PYTHON_TYPES[expected["type"]]) or (
            is_bool and expected["type"] != "boolean"
        ):
            problems.append(f"'{name}' must be of type {expected['type']}")
        elif "enum" in expected and value not in expected["enum"]:
            problems.append(f"'{name}' must be one of {expected['enum']}")
    return problems


# endregion

# ------------------------------------------------------------------- 3. run one call


# region: execute
def execute(call: ToolCall, tools: dict[str, Tool]) -> str:
    """Run one tool call and return the text that goes back to the model.

    This function never raises. A wrong name, bad arguments or a crash inside the tool
    all become an ``{"error": ...}`` result, because the model can read an error and
    try again, while an exception here would end the conversation.
    """
    if INVALID_ARGUMENTS_KEY in call.arguments:
        return json.dumps({"error": "the tool call was not valid JSON"})
    if call.name not in tools:
        return json.dumps({"error": f"unknown tool '{call.name}'. Available: {sorted(tools)}"})
    problems = validate_arguments(tools[call.name].spec.parameters, call.arguments)
    if problems:
        return json.dumps({"error": "; ".join(problems)})
    try:
        return json.dumps(tools[call.name].run(**call.arguments), allow_nan=False)
    except Exception as error:
        return json.dumps({"error": str(error)})


# endregion

# ------------------------------------------------------------------------ 4. the loop


class ToolLoopLimitError(RuntimeError):
    """The model was still asking for tools when the turn limit was reached."""


# region: loop
def run_tool_loop(
    llm: LLM,
    messages: Sequence[Message],
    tools: Sequence[Tool],
    *,
    max_turns: int = 6,
    on_completion: Callable[[Any], None] | None = None,
) -> list[Message]:
    """Call the model until it answers in words. Returns the whole conversation.

    Each turn: send every message so far plus the tool descriptions. If the model
    stops with ``tool_use``, run each call it asked for, append one ``tool`` message
    per call, and go round again. Any other stop reason ends the loop.
    """
    messages = list(messages)
    by_name = {t.spec.name: t for t in tools}
    specs = [t.spec for t in tools]
    for _ in range(max_turns):
        completion = llm.chat(messages, tools=specs)
        if on_completion:
            on_completion(completion)
        messages.append(completion.message)
        if completion.stop_reason != "tool_use":
            return messages
        for call in completion.tool_calls:
            messages.append(Message.tool(call.id, execute(call, by_name)))
    raise ToolLoopLimitError(f"The model was still calling tools after {max_turns} turns.")


# endregion

# ------------------------------------------------------------------- the demo tools
#
# Both tools are deterministic and offline, so every run of the lesson gives the same
# numbers. The "weather" is a fixed table, not a forecast.

WEATHER_CELSIUS = {
    "cairo": (31, "clear"),
    "lima": (19, "overcast"),
    "oslo": (-4, "snow"),
    "paris": (7, "light rain"),
    "sydney": (24, "sunny"),
    "tokyo": (11, "cloudy"),
}


def get_weather(city: str, unit: Literal["celsius", "fahrenheit"] = "celsius") -> dict[str, Any]:
    """Get the current temperature and sky conditions for a city."""
    key = city.strip().lower()
    if key not in WEATHER_CELSIUS:
        known = ", ".join(name.title() for name in WEATHER_CELSIUS)
        raise ValueError(f"no weather data for '{city}'. Known cities: {known}")
    celsius, sky = WEATHER_CELSIUS[key]
    temperature = celsius if unit == "celsius" else round(celsius * 9 / 5 + 32, 1)
    return {"city": key.title(), "temperature": temperature, "unit": unit, "sky": sky}


def power(base: float, exponent: float) -> float:
    """A bounded ``**``: "9 ** 9 ** 9" is eleven characters and would keep a computer busy for years."""
    if abs(exponent) > 100:
        raise ValueError("exponents above 100 are not allowed")
    return base**exponent


OPERATORS: dict[type, Callable[..., float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: power,
    ast.USub: operator.neg,
}


def calculate(expression: str) -> dict[str, Any]:
    """Evaluate an arithmetic expression such as "(31 - 4) * 2". Supports + - * / ** and parentheses."""

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.left), evaluate(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.operand))
        raise ValueError(f"only numbers and + - * / ** are allowed, got: {expression}")

    # Never pass a model's text to eval(). Parse it, and walk only the nodes you allow.
    return {"expression": expression, "result": evaluate(ast.parse(expression, mode="eval").body)}


DEMO_TOOLS = [tool(get_weather), tool(calculate)]
SYSTEM_PROMPT = "You are a concise assistant. Use the tools when they help. Answer in one sentence."


def scripted_demo_llm() -> ScriptedLLM:
    """A stand-in model that plays one fixed conversation, so the demo runs with no download."""
    return ScriptedLLM(
        [
            Message.assistant(
                tool_calls=[
                    ToolCall("call_1", "get_weather", {"city": "Cairo"}),
                    ToolCall("call_2", "get_weather", {"city": "Oslo"}),
                ]
            ),
            Message.assistant(
                tool_calls=[ToolCall("call_3", "calculate", {"expression": "31 - -4"})]
            ),
            "Cairo is 35 °C warmer than Oslo right now (31 °C against -4 °C).",
        ]
    )


def main() -> None:
    backend = os.environ.get("AIO_LLM", "scripted")
    llm = scripted_demo_llm() if backend == "scripted" else get_llm()
    question = "How many degrees warmer is Cairo than Oslo right now?"
    print(f"model: {llm.model}\n")
    print("The model is shown these tool descriptions:")
    for t in DEMO_TOOLS:
        print(" ", json.dumps(t.spec.parameters), "<-", t.spec.name)
    print()
    conversation = run_tool_loop(
        llm, [Message.system(SYSTEM_PROMPT), Message.user(question)], DEMO_TOOLS
    )
    for message in conversation:
        for call in message.tool_calls:
            print(f"{'assistant':>9} → call {call.name}({json.dumps(call.arguments)})  [{call.id}]")
        if message.content:
            label = f"tool [{message.tool_call_id}]" if message.role == "tool" else message.role
            print(
                f"{label:>9} : {message.content}"
                if message.role != "tool"
                else f"{'tool':>9} ← {message.content}  [{message.tool_call_id}]"
            )


if __name__ == "__main__":
    main()
