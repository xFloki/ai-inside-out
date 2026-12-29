"""The four tools of the coding agent: look, read, edit, run.

Real coding agents ship a very similar set. The interesting one is
``edit_file``: the model does not rewrite the file, it names the exact text to
replace, and the edit is refused unless that text occurs exactly once.
"""

from __future__ import annotations

from pathlib import Path

from lessons.common.llm import ToolSpec
from lessons.m08_agents.l06_coding_and_computer_use.agent import Tool, ToolError
from lessons.m08_agents.l06_coding_and_computer_use.sandbox import SandboxError, Workspace


def _schema(**properties: str) -> dict:
    """A JSON Schema for string arguments: name -> description."""
    return {
        "type": "object",
        "properties": {
            name: {"type": "string", "description": d} for name, d in properties.items()
        },
        "required": list(properties),
    }


# region: specs
SPECS = {
    "list_files": ToolSpec("list_files", "List every file in the project.", _schema()),
    "read_file": ToolSpec(
        "read_file",
        "Read a file. Each line comes back with its line number.",
        _schema(path="Path relative to the project root."),
    ),
    "edit_file": ToolSpec(
        "edit_file",
        "Replace `old` with `new` in a file. `old` must match exactly one place in the file, "
        "including indentation.",
        _schema(
            path="Path relative to the project root.",
            old="Text to replace.",
            new="Its replacement.",
        ),
    ),
    "run_tests": ToolSpec(
        "run_tests", "Run the whole test suite and return its output.", _schema()
    ),
}
# endregion


def coding_tools(workspace: Workspace) -> dict[str, Tool]:
    """The four tools, bound to one workspace."""

    def file_at(path: str) -> Path:
        try:
            target = workspace.resolve(path)
        except SandboxError as error:
            raise ToolError(str(error)) from error
        if not target.is_file():
            raise ToolError(f"there is no file {path!r}. Call list_files to see what exists.")
        return target

    def list_files() -> str:
        return "\n".join(workspace.list_files())

    def read_file(path: str) -> str:
        lines = file_at(path).read_text(encoding="utf-8").splitlines()
        return "\n".join(f"{number:>3} | {line}" for number, line in enumerate(lines, start=1))

    # region: edit_file
    def edit_file(path: str, old: str, new: str) -> str:
        target = file_at(path)
        text = target.read_text(encoding="utf-8")
        matches = text.count(old) if old else 0
        if matches == 0:
            raise ToolError(
                f"`old` was not found in {path}. It must match the file exactly, including "
                "indentation. Read the file again and copy the text from it."
            )
        if matches > 1:
            raise ToolError(
                f"`old` matches {matches} places in {path}. Include more of the surrounding "
                "text so that it matches exactly one."
            )
        line = text[: text.index(old)].count("\n") + 1
        target.write_text(text.replace(old, new), encoding="utf-8")
        return f"Edited {path} at line {line}."

    # endregion

    def run_tests() -> str:
        return workspace.run_tests().output

    handlers = {
        "list_files": list_files,
        "read_file": read_file,
        "edit_file": edit_file,
        "run_tests": run_tests,
    }
    return {name: Tool(SPECS[name], handler) for name, handler in handlers.items()}
