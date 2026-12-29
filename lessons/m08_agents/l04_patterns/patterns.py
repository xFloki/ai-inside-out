"""Agent patterns: the five workflow patterns, each as one short function.

A workflow is a set of model calls wired together by your code. The model writes the
text; your code decides what is called next. The five functions below are the five
patterns named in "Building effective agents" (Schluntz and Zhang, Anthropic, 2024),
in the order the page explains them.

Every function takes any ``LLM`` from ``lessons.common.llm``. ``ask(llm, node, prompt)``
is one model call: it sends the prompt and returns the text of the reply. ``node`` only
names the box of the flow diagram the call belongs to (see ``tracing.py``).

Run the demo from the repository root:

    uv run python -m lessons.m08_agents.l04_patterns.demo
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from lessons.common.llm import LLM
from lessons.m08_agents.l04_patterns.tracing import ask, note, parallel

Gate = Callable[[str], bool]


# region: chain
def chain(
    llm: LLM,
    text: str,
    steps: Sequence[tuple[str, str]],
    gates: Mapping[str, Gate] | None = None,
) -> str | None:
    """Prompt chaining: each step's output is the next step's input.

    ``steps`` is a list of ``(name, template)``; ``{input}`` in a template is replaced
    by the previous output. A gate is a plain function that checks one step's output.
    If it returns False the chain stops, and the later calls are never paid for.
    """
    gates = gates or {}
    for name, template in steps:
        text = ask(llm, name, template.format(input=text))
        if name in gates:
            passed = gates[name](text)
            note(llm, "gate", f"after {name}: {'pass' if passed else 'stop'}")
            if not passed:
                return None
    return text


# endregion


# region: route
def route(llm: LLM, text: str, routes: Mapping[str, str], *, fallback: str) -> tuple[str, str]:
    """Routing: one call classifies the input, then the prompt written for that class answers.

    ``routes`` maps a label to a prompt template. The model picks the branch, but it can
    only pick among the branches you wrote: any other label goes to ``fallback``.
    """
    labels = ", ".join(routes)
    reply = ask(
        llm,
        "classify",
        f"Classify the text below as one of: {labels}.\nReply with the label only.\n\n{text}",
    )
    label = reply.strip().lower()
    if label in routes:
        note(llm, "dispatch", f"label '{label}'")
    else:
        note(llm, "dispatch", f"unknown label '{label}', using '{fallback}'")
        label = fallback
    return label, ask(llm, label, routes[label].format(input=text))


# endregion


# region: parallel
def parallel_sections(llm: LLM, text: str, sections: Mapping[str, str]) -> str:
    """Parallelization by sectioning: one call per independent part, combined in code."""
    with parallel(llm):  # no call needs another call's answer, so they can run at once
        answers = {
            name: ask(llm, name, template.format(input=text)) for name, template in sections.items()
        }
    note(llm, "combine", f"joined {len(answers)} answers")
    return "\n".join(f"{name}: {answer}" for name, answer in answers.items())


def parallel_vote(
    llm: LLM, text: str, voters: Sequence[str], *, min_yes: int | None = None
) -> tuple[bool, list[bool]]:
    """Parallelization by voting: ask one yes/no question several ways, count in code.

    ``voters`` are prompt templates that ask the same question from different angles.
    The decision is yes when at least ``min_yes`` voters say yes (default: a majority).
    """
    with parallel(llm):
        replies = [
            ask(llm, f"voter_{i + 1}", template.format(input=text))
            for i, template in enumerate(voters)
        ]
    votes = [reply.strip().upper().startswith("YES") for reply in replies]
    needed = min_yes if min_yes is not None else len(votes) // 2 + 1
    decision = sum(votes) >= needed
    note(llm, "tally", f"{sum(votes)} of {len(votes)} said yes, {needed} needed")
    return decision, votes


# endregion


# region: orchestrate
def orchestrate(llm: LLM, task: str, *, max_workers: int = 4) -> str:
    """Orchestrator-workers: the model splits the task at run time, workers do the parts.

    The shape (plan, work, combine) is fixed by this function. How many workers run,
    and what each one is asked, is decided by the orchestrator's reply.
    """
    plan = ask(
        llm,
        "orchestrator",
        f"Break this task into independent subtasks, at most {max_workers}.\n"
        f"Reply with one subtask per line and nothing else.\n\nTask: {task}",
    )
    subtasks = [line.strip("-* ").strip() for line in plan.splitlines() if line.strip()]
    listed, subtasks = len(subtasks), subtasks[:max_workers]
    dropped = f", {listed - max_workers} dropped" if listed > max_workers else ""
    note(llm, "plan", f"{len(subtasks)} subtasks{dropped}")
    with parallel(llm):
        results = [
            ask(
                llm,
                f"worker_{i + 1}",
                f"You are one worker on a larger task.\nOverall task: {task}\n"
                f"Your subtask: {subtask}\nReturn only your part.",
            )
            for i, subtask in enumerate(subtasks)
        ]
    parts = "\n".join(f"- {subtask}: {result}" for subtask, result in zip(subtasks, results))
    return ask(
        llm,
        "synthesize",
        f"Combine these results into one answer.\n\nOverall task: {task}\n\nResults:\n{parts}",
    )


# endregion


# region: evaluate
def evaluate_optimize(
    llm: LLM, task: str, criteria: str, *, max_rounds: int = 3
) -> tuple[str, bool, int]:
    """Evaluator-optimizer: one call writes, another judges, and the critique goes back in.

    Returns ``(draft, accepted, rounds)``. The loop ends when the evaluator replies PASS.
    ``max_rounds`` is the part your code keeps: without it a strict evaluator loops forever.
    """
    draft, feedback = "", []
    for round_number in range(1, max_rounds + 1):
        prompt = f"Write: {task}"
        if feedback:
            fixes = "\n".join(f"- {line}" for line in feedback)
            prompt += f"\n\nYour last attempt: {draft}\nFix this:\n{fixes}"
        draft = ask(llm, "generate", prompt)
        verdict = ask(
            llm,
            "evaluate",
            "Evaluate the attempt against the criteria.\n"
            "Reply PASS, or one line that says what to fix.\n\n"
            f"Criteria: {criteria}\nAttempt: {draft}",
        ).strip()
        accepted = verdict.upper().startswith("PASS")
        note(llm, "check", f"round {round_number}: {'accepted' if accepted else 'revise'}")
        if accepted:
            return draft, True, round_number
        feedback.append(verdict)
    return draft, False, max_rounds


# endregion
