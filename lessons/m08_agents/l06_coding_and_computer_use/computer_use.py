"""Computer use on a toy screen: the same loop, with a screenshot in and clicks out.

A computer-use agent has no API for the application in front of it. It gets a
picture of the screen, answers with an action such as "left click at (108, 88)",
and gets a new picture. The tool names here (``screenshot``, ``left_click`` with a
``coordinate``, ``type`` with ``text``) follow the ones in Anthropic's computer use
tool.

What is simplified: a real screenshot is an image, and the model has to find the
checkbox from its pixels. This toy screen describes itself in text, with the
position of every element. Clicking is still done by coordinate, so a click can
still miss, and the only way to find out is to look again.

Run the demo from the repository root:

    uv run python -m lessons.m08_agents.l06_coding_and_computer_use.computer_use
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from lessons.common.llm import LLM, Message, ScriptedLLM, ToolCall, ToolSpec
from lessons.m08_agents.l06_coding_and_computer_use.agent import Run, Tool, run_agent

SCREEN_SIZE = (320, 200)  # width, height in pixels


@dataclass(frozen=True)
class Element:
    id: str
    kind: str  # "text_field", "checkbox", "button" or "label"
    label: str
    rect: tuple[int, int, int, int]  # x, y, width, height; the origin is the top left corner

    def contains(self, x: int, y: int) -> bool:
        left, top, width, height = self.rect
        return left <= x < left + width and top <= y < top + height

    @property
    def center(self) -> tuple[int, int]:
        left, top, width, height = self.rect
        return (left + width // 2, top + height // 2)


ELEMENTS = (
    Element("name", "text_field", "Display name", (110, 36, 180, 24)),
    Element("dark_box", "checkbox", "Dark mode", (110, 86, 16, 16)),
    Element("dark_label", "label", "Dark mode", (134, 86, 80, 16)),
    Element("save", "button", "Save", (220, 150, 70, 28)),
)


# region: screen
class Screen:
    """A settings form. It only changes when a click or a key press reaches it."""

    def __init__(self) -> None:
        self.name, self.dark_mode, self.saved, self.focus = "", False, False, None

    def screenshot(self) -> str:
        """What the agent sees. A real one is an image; this one is the same facts as text."""
        values = {
            "name": f'"{self.name}"' + (" (focused)" if self.focus == "name" else ""),
            "dark_box": "checked" if self.dark_mode else "unchecked",
            "save": "saved" if self.saved else "not saved yet",
        }
        lines = [f"Settings window, {SCREEN_SIZE[0]}x{SCREEN_SIZE[1]} pixels"]
        for e in ELEMENTS:
            x, y, w, h = e.rect
            value = f": {values[e.id]}" if e.id in values else ""
            lines.append(f"{e.kind} [{e.label}] at x={x} y={y} width={w} height={h}{value}")
        return "\n".join(lines)

    def left_click(self, coordinate: list[int]) -> str:
        """Click a pixel. Only the element under it reacts, and a label does nothing."""
        hit = next((e for e in ELEMENTS if e.contains(*coordinate)), None)
        self.focus = "name" if hit and hit.id == "name" else None
        if hit and hit.id == "dark_box":
            self.dark_mode = not self.dark_mode
        if hit and hit.id == "save":
            self.saved = True
        return "OK"  # the tool does not say what was hit: the next screenshot does

    def type(self, text: str) -> str:
        """Keys go to the focused field. With nothing focused they are lost."""
        if self.focus == "name":
            self.name += text
            self.saved = False
        return "OK"

    # endregion

    def state(self) -> dict:
        return {
            "name": self.name,
            "dark_mode": self.dark_mode,
            "saved": self.saved,
            "focus": self.focus,
        }

    def hit(self, coordinate: Sequence[int]) -> str | None:
        """The id of the element under a pixel, for the replay on the page."""
        return next((e.id for e in ELEMENTS if e.contains(*coordinate)), None)


def computer_tools(screen: Screen) -> dict[str, Tool]:
    """The screen as three tools for the agent loop."""
    point = {"type": "array", "items": {"type": "integer"}, "description": "[x, y] in pixels."}
    click_schema = {
        "type": "object",
        "properties": {"coordinate": point},
        "required": ["coordinate"],
    }
    type_schema = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }
    return {
        "screenshot": Tool(ToolSpec("screenshot", "Look at the screen."), screen.screenshot),
        "left_click": Tool(
            ToolSpec("left_click", "Click a pixel.", click_schema), screen.left_click
        ),
        "type": Tool(ToolSpec("type", "Type text.", type_schema), screen.type),
    }


SYSTEM = "You control a computer through screenshots, clicks and typing. Check each result."
TASK = "Set the display name to Ada, turn on dark mode, and save."


def _center(screenshot: str, kind: str) -> list[int]:
    """Where the scripted model clicks: the middle of the element, read off the screenshot."""
    x, y, w, h = map(
        int, re.search(rf"{kind} .* x=(\d+) y=(\d+) width=(\d+) height=(\d+)", screenshot).groups()
    )
    return [x + w // 2, y + h // 2]


def scripted_model() -> ScriptedLLM:
    """One function per turn. Its second click aims at the words "Dark mode" and misses the box."""

    def last(messages: Sequence[Message]) -> str:
        return next(m.content for m in reversed(messages) if m.role == "tool" and m.content != "OK")

    def act(n: int, thought: str, tool: str, **arguments) -> Message:
        return Message.assistant(thought, [ToolCall(f"call_{n}", tool, arguments)])

    def look(n: int, thought: str):
        return lambda messages: act(n, thought, "screenshot")

    return ScriptedLLM(
        [
            look(1, "First I look at the screen.")(()),
            lambda m: act(
                2,
                "Click the name field to focus it.",
                "left_click",
                coordinate=_center(last(m), "text_field"),
            ),
            lambda m: act(3, "Type the name.", "type", text="Ada"),
            lambda m: act(
                4, 'Click "Dark mode".', "left_click", coordinate=_center(last(m), "label")
            ),
            look(5, "Check that it worked."),
            lambda m: act(
                6,
                "Still unchecked: I clicked the words, not the box. Click the box.",
                "left_click",
                coordinate=_center(last(m), "checkbox"),
            ),
            look(7, "Check again."),
            lambda m: act(
                8,
                "Name set, dark mode checked. Click Save.",
                "left_click",
                coordinate=_center(last(m), "button"),
            ),
            look(9, "Confirm that it saved."),
            "Done: the display name is Ada, dark mode is on, and the settings are saved.",
        ]
    )


def use_the_computer(llm: LLM | None = None) -> tuple[Run, Screen]:
    screen = Screen()
    run = run_agent(llm or scripted_model(), SYSTEM, TASK, computer_tools(screen), max_steps=12)
    return run, screen


def main() -> None:
    run, screen = use_the_computer()
    for step in run.steps:
        if step.kind == "tool_call":
            print(f"{step.call:>2}  {step.tool}({step.arguments or ''})")
        elif step.kind in ("thought", "answer"):
            print(f"{step.call:>2}  {step.kind}: {step.text}")
    print(f"\nfinal state: {screen.state()}")


if __name__ == "__main__":
    main()
