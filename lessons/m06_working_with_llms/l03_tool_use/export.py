"""Export the data that the "Tool use" page shows.

    uv run python -m lessons.m06_working_with_llms.l03_tool_use.export

Writes to web/public/data/m06_working_with_llms/l03_tool_use/. Running it twice gives identical files.

The conversations come from ``recordings.json``, recorded once from a real model by
``record.py``. This script does not call a model. It checks that the recording still
agrees with the code in ``tool_use.py`` (same tool results, same parsed calls) and
reshapes it into the list of steps the message-flow piece plays.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lessons.common.export import write_json
from lessons.common.llm import Message, parse_tool_call_tags
from lessons.common.seeds import seed_everything
from lessons.m06_working_with_llms.l03_tool_use.tool_use import DEMO_TOOLS, SYSTEM_PROMPT, execute

LESSON = "m06_working_with_llms/l03_tool_use"
SEED = 0
RECORDINGS = Path(__file__).with_name("recordings.json")

#: What each recorded scenario is there to show: (title, one-line takeaway).
SCENARIOS = {
    "single_call": (
        "One call",
        "The model asks for a tool, your code runs it, and the model reads the result.",
    ),
    "optional_argument": (
        "An optional argument",
        "The schema says unit is optional and lists its two values. The model fills it in when the question needs it.",
    ),
    "two_calls": (
        "Two calls in one turn",
        "A model can ask for several tools at once. Every call gets its own result, in the same order.",
    ),
    "tool_error": (
        "The tool fails",
        "The error goes back as a normal tool result, and the model explains it instead of crashing.",
    ),
    "no_tool": (
        "No tool needed",
        "Tools are offered, not forced. The model answers directly when it already knows.",
    ),
    "missed_call": (
        "A missed call",
        "The question needs two lookups, and this small model answers that it has no data. Calling a tool is a decision the model makes, and it can make the wrong one.",
    ),
    "clearer_question": (
        "The same task, asked clearly",
        "Saying which lookups are needed is enough: two calls in one turn, then the subtraction in its head.",
    ),
}


def load_recording() -> dict[str, Any]:
    return json.loads(RECORDINGS.read_text())


def check_recording(recording: dict[str, Any]) -> None:
    """Fail loudly if the recording no longer matches what the code in this lesson does."""
    tools = {tool.spec.name: tool for tool in DEMO_TOOLS}
    for scenario in recording["scenarios"]:
        messages = [Message.from_dict(m) for m in scenario["messages"]]
        if messages[0] != Message.system(SYSTEM_PROMPT):
            raise ValueError(f"{scenario['id']}: recorded with a different system prompt")
        assistant_turns = [m for m in messages if m.role == "assistant"]
        for call, turn in zip(scenario["calls"], assistant_turns, strict=True):
            text, tool_calls = parse_tool_call_tags(call["output"])
            if (text, tool_calls) != (turn.content, turn.tool_calls):
                raise ValueError(f"{scenario['id']}: raw output does not parse to the message")
        results = {m.tool_call_id: m.content for m in messages if m.role == "tool"}
        for turn in assistant_turns:
            for tool_call in turn.tool_calls:
                if execute(tool_call, tools) != results[tool_call.id]:
                    raise ValueError(f"{scenario['id']}: tool result differs from the code")


def to_steps(messages: list[Message]) -> list[dict[str, Any]]:
    """One step per arrow in the diagram: who sends what to whom."""
    steps: list[dict[str, Any]] = []
    llm_call = -1
    for message in messages:
        if message.role == "user":
            steps.append(
                {"kind": "question", "from": "user", "to": "model", "text": message.content}
            )
        elif message.role == "assistant":
            llm_call += 1
            for call in message.tool_calls:
                step = {"kind": "call", "from": "model", "to": "tools", "llmCall": llm_call}
                steps.append(
                    {**step, "id": call.id, "name": call.name, "arguments": call.arguments}
                )
            if not message.tool_calls:
                step = {"kind": "answer", "from": "model", "to": "user", "llmCall": llm_call}
                steps.append({**step, "text": message.content})
        elif message.role == "tool":
            result = json.loads(message.content)
            step = {"kind": "result", "from": "tools", "to": "model", "id": message.tool_call_id}
            steps.append({**step, "result": result, "isError": "error" in result})
    return steps


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    seed_everything(SEED)
    recording = load_recording()
    check_recording(recording)
    scenarios = []
    for scenario in recording["scenarios"]:
        title, takeaway = SCENARIOS[scenario["id"]]
        messages = [Message.from_dict(m) for m in scenario["messages"]]
        scenarios.append(
            {
                "id": scenario["id"],
                "title": title,
                "takeaway": takeaway,
                "steps": to_steps(messages),
                "llmCalls": [
                    {
                        "prompt": call["prompt"],
                        "output": call["output"],
                        "stopReason": call["stop_reason"],
                        "inputTokens": call["input_tokens"],
                        "outputTokens": call["output_tokens"],
                        "seconds": call["seconds"],
                    }
                    for call in scenario["calls"]
                ],
            }
        )
    return {
        "model": recording["model"],
        "hardware": recording["hardware"],
        "decoding": recording["decoding"],
        "system": SYSTEM_PROMPT,
        "tools": [
            {
                "name": tool.spec.name,
                "description": tool.spec.description,
                "parameters": tool.spec.parameters,
            }
            for tool in DEMO_TOOLS
        ],
        "scenarios": scenarios,
    }


def main() -> None:
    path = write_json(LESSON, "flows", build(), seed=SEED)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
