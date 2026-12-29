"""Agent Skills: instructions the agent loads only when a task calls for them.

A skill is a folder with a ``SKILL.md`` file: a short YAML header (``name`` and
``description``) and a Markdown body with the actual instructions. The format
is the Agent Skills specification (https://agentskills.io/specification).

The point is progressive disclosure, in three levels:

1. **Metadata.** The name and description of every installed skill are in the
   system prompt from the start. About 100 tokens per skill.
2. **Instructions.** The body of one skill enters the context when the agent
   decides the task needs it, here through a ``load_skill`` tool.
3. **Resources.** Scripts and reference files the body points to, read only if
   needed. This lesson's skills have none.

So an agent can carry dozens of skills and pay the full price for only the one
it uses.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from lessons.common.llm import ToolSpec, estimate_tokens
from lessons.m08_agents.l06_coding_and_computer_use.agent import Tool, ToolError

SKILLS_DIR = Path(__file__).parent / "skills"
NAME_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")  # lowercase, digits, single hyphens


class SkillError(ValueError):
    """A SKILL.md file that does not follow the specification."""


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    body: str


# region: parse
def parse_skill(folder: Path) -> Skill:
    """Read ``folder/SKILL.md``: a header between two ``---`` lines, then the instructions."""
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise SkillError(f"{folder.name}: SKILL.md must start with a header between --- lines.")
    header, body = text[4:].split("\n---\n", 1)
    # The header is YAML. These files only use `key: value` lines, so that is all we parse.
    fields = dict(line.split(": ", 1) for line in header.splitlines() if ": " in line)
    name, description = fields.get("name", ""), fields.get("description", "")
    if not NAME_PATTERN.fullmatch(name) or len(name) > 64:
        raise SkillError(f"{folder.name}: name must be lowercase-with-hyphens, at most 64 chars.")
    if name != folder.name:
        raise SkillError(f"{folder.name}: name {name!r} must match the folder name.")
    if not 1 <= len(description) <= 1024:
        raise SkillError(f"{folder.name}: description must be 1 to 1024 characters.")
    return Skill(name, description, body.strip())


def discover_skills(root: Path = SKILLS_DIR) -> list[Skill]:
    """Every skill under ``root``, sorted by name."""
    return [parse_skill(file.parent) for file in sorted(root.glob("*/SKILL.md"))]


# endregion


# region: disclose
def skills_metadata(skills: Sequence[Skill]) -> str:
    """Level 1: the block that goes into the system prompt. One line per skill."""
    lines = ["Skills (call load_skill with a name to read its instructions):"]
    lines += [f"- {skill.name}: {skill.description}" for skill in skills]
    return "\n".join(lines)


def load_skill_tool(skills: Sequence[Skill]) -> Tool:
    """Level 2: a tool that returns the body of one skill."""
    by_name = {skill.name: skill for skill in skills}

    def load_skill(name: str) -> str:
        if name not in by_name:
            raise ToolError(f"there is no skill {name!r}. Skills: {', '.join(by_name)}.")
        return by_name[name].body

    spec = ToolSpec(
        "load_skill",
        "Read the full instructions of a skill listed in the system prompt.",
        {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "The skill's name."}},
            "required": ["name"],
        },
    )
    return Tool(spec, load_skill)


# endregion


def token_report(skills: Sequence[Skill], loaded: Sequence[str]) -> dict:
    """What progressive disclosure saved: tokens in context versus tokens left on disk."""
    return {
        "available": [
            {
                "name": skill.name,
                "description": skill.description,
                "metadata_tokens": estimate_tokens(f"- {skill.name}: {skill.description}"),
                "body_tokens": estimate_tokens(skill.body),
                "loaded": skill.name in loaded,
            }
            for skill in skills
        ],
        "loaded": list(loaded),
        "metadata_tokens": estimate_tokens(skills_metadata(skills)),
        "loaded_body_tokens": sum(estimate_tokens(s.body) for s in skills if s.name in loaded),
        "all_bodies_tokens": sum(estimate_tokens(s.body) for s in skills),
    }
