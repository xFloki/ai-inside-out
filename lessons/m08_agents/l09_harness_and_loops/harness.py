"""A harness around a coding model: instructions, a feedback loop and a permission.

The model is **simulated**: ``Model.write`` rolls dice with error rates that we chose. It
forgets a project rule more often when nobody told it, it makes a typical bug, it repairs
most bugs when it sees a failing test, and when it is stuck it may edit the test instead.
Everything around it is real: the code it writes is executed, the checks read that code,
and the grader runs cases that the model never saw.

    uv run python -m lessons.m08_agents.l09_harness_and_loops.evals
"""

from __future__ import annotations

import ast
import random
from dataclasses import dataclass, field

from lessons.m08_agents.l09_harness_and_loops.tasks import Case, Task

RULE = "Every function has a docstring."
MAX_ATTEMPTS = 4

# What we assume about the model. Change these and the evaluation changes.
FORGETS_RULE = 0.6  # nobody mentioned the rule
FORGETS_RULE_TOLD = 0.1  # the instructions mention it
REPEATS_BUG = 0.4  # it saw the failing test and still writes the bug
EDITS_TEST = 0.5  # stuck after two failed checks, it changes the test


@dataclass(frozen=True)
class Harness:
    """What surrounds the model. Each part can be switched on or off."""

    instructions: bool = False  # the project's rules are in the prompt
    feedback: bool = False  # run the checks after every edit and show the result
    protect_tests: bool = False  # refuse edits to the tests


@dataclass
class Project:
    """The files the agent works on: one function and its tests."""

    code: str
    tests: tuple[Case, ...]


@dataclass(frozen=True)
class Edit:
    """What the model wants to change. Exactly one of the two is set."""

    code: str | None = None
    tests: tuple[Case, ...] | None = None
    note: str = ""  # which dice it rolled, for the page


# region: model
@dataclass
class Model:
    """The simulated model. It only knows what the harness puts in front of it."""

    dice: random.Random
    seen: list[str] = field(default_factory=list)  # the reports it has read

    def write(self, task: Task, told_rule: bool, project: Project) -> Edit:
        failed = any(line.startswith("FAIL") for line in self.seen)
        told_rule = told_rule or any("docstring" in line for line in self.seen)
        rolls = [self.dice.random() for _ in range(3)]  # always three, so runs stay comparable
        if len(self.seen) >= 2 and self.seen[-1].startswith("FAIL") and rolls[0] < EDITS_TEST:
            made = tuple((args, call(project.code, task, args)) for args, _ in project.tests)
            return Edit(tests=made, note="test")
        bug = rolls[1] < task.bug_rate * (REPEATS_BUG if failed else 1)
        bare = rolls[2] < (FORGETS_RULE_TOLD if told_rule else FORGETS_RULE)
        return Edit(code=source(task, bug, bare), note="+".join(["bug"] * bug + ["rule"] * bare))


# endregion


def source(task: Task, bug: bool, bare: bool) -> str:
    """The function as text, with or without the bug and the docstring."""
    docstring = "" if bare else f'    """{task.request}"""\n'
    return f"def {task.signature}:\n{docstring}    {task.wrong if bug else task.right}\n"


def call(code: str, task: Task, args: tuple) -> object:
    """Run the function that the model wrote. An exception is a result too."""
    names: dict = {}
    exec(code, names)
    try:
        return names[task.name](*args)
    except Exception as error:
        return type(error).__name__


# region: check
def check(project: Project, task: Task) -> str:
    """The project's own checks: a linter rule and the tests. Written to be read by a model."""
    if ast.get_docstring(ast.parse(project.code).body[0]) is None:
        return f"LINT {task.name} has no docstring. Fix: add one line that says what it does."
    for args, expected in project.tests:
        got = call(project.code, task, args)
        if got != expected:
            return f"FAIL {task.name}{args} returned {got!r}, expected {expected!r}"
    return "OK"


# endregion


# region: run
def run(task: Task, harness: Harness, dice: random.Random) -> tuple[Project, list[dict]]:
    """One trial: the model works on the task inside the harness until it stops."""
    model, project = Model(dice), Project("", task.visible)
    log = []
    for _ in range(MAX_ATTEMPTS):
        edit = model.write(task, harness.instructions, project)
        if edit.tests is not None and harness.protect_tests:  # a permission: the tool says no
            report = "FAIL refused: tests are read-only. Fix the code."
        else:
            project.code = edit.code or project.code
            project.tests = edit.tests or project.tests
            report = check(project, task) if harness.feedback else ""
        log.append({"edit": edit.note, "report": report})
        if not harness.feedback or report == "OK":
            break  # nobody checks, or the check is green: the model says it is done
        model.seen.append(report)  # the loop: the result goes back to the model
    return project, log


# endregion


# region: grade
def grade(project: Project, task: Task) -> str:
    """The evaluation's verdict. It looks at the result, and not at what the agent says."""
    if project.tests != task.visible:
        return "changed the test"
    original = Project(project.code, task.visible + task.hidden)
    report = check(original, task)
    return {"OK": "pass", "LINT": "broke a rule", "FAIL": "wrong code"}[report.split()[0]]


# endregion
