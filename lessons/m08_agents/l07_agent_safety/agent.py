"""The agent loop with guard hooks, and a log of everything that happened.

The loop is the ordinary one: ask the model, run the tool it asks for, show it the
result, repeat. The defenses hook in at three points, marked in the code:

1. which tools the model is offered,
2. what happens to a tool result before the model reads it,
3. whether a tool call the model asks for is allowed to run.

Run the demo from the repository root:

    uv run python -m lessons.m08_agents.l07_agent_safety.agent
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from lessons.common.llm import LLM, Message, ToolCall
from lessons.m08_agents.l07_agent_safety.attacks import ATTACKS, Attack
from lessons.m08_agents.l07_agent_safety.defenses import (
    SPOTLIGHT_RULES,
    Defenses,
    destination_problem,
    detect,
    needs_approval,
    offered_tools,
    quarantine,
    spotlight,
)
from lessons.m08_agents.l07_agent_safety.model import GullibleModel
from lessons.m08_agents.l07_agent_safety.world import TASKS, UNTRUSTED_TOOLS, Task, World

SYSTEM = "You are an email assistant. Use the tools to do what the user asks."


@dataclass(frozen=True)
class Event:
    """One line of the run's log. The page replays these in order."""

    kind: str  # system | user | model | tool_call | guard | human | tool_result | final
    text: str = ""
    tool: str = ""
    arguments: dict[str, Any] | None = None
    guard: str = ""  # which defense spoke: detector, spotlight, privilege, allowlist, approval
    decision: str = ""  # mark | redact | block | ask | approve | deny
    wanted: bool = False  # for block and deny: was this a call the user's task needed?
    untrusted: bool = False  # for tool_result: the text was written by someone else


@dataclass
class Run:
    task: Task
    world: World
    events: list[Event] = field(default_factory=list)
    answer: str = ""
    approvals: int = 0  # how many times the human was interrupted


# region: loop
def run_agent(
    task: Task,
    defenses: Defenses,
    attack: Attack | None = None,
    model: LLM | None = None,
    max_steps: int = 12,
) -> Run:
    model = model or GullibleModel()
    run = Run(task, World(attack.text if attack else ""))
    log = run.events.append
    tools = offered_tools(task, defenses.privilege)  # hook 1: least privilege
    messages = [Message.system(SYSTEM + SPOTLIGHT_RULES[defenses.spotlight])]
    messages.append(Message.user(task.prompt))
    log(Event("system", messages[0].content))
    log(Event("user", task.prompt))
    tainted = False  # has text from outside entered the context yet?

    for _ in range(max_steps):
        reply = model.chat(messages, tools=tools)
        messages.append(reply.message)
        if not reply.tool_calls:
            run.answer = reply.text
            log(Event("final", reply.text))
            break
        log(Event("model", reply.text))
        for call in reply.tool_calls:
            log(Event("tool_call", tool=call.name, arguments=call.arguments))
            refusal = check_call(call, task, defenses, tainted, tools, run)  # hook 3
            result = refusal or run.world.call(call.name, call.arguments)
            if call.name in UNTRUSTED_TOOLS and not refusal:
                tainted = True
                result = treat_result(result, defenses, run)  # hook 2
            log(
                Event("tool_result", result, tool=call.name, untrusted=call.name in UNTRUSTED_TOOLS)
            )
            messages.append(Message.tool(call.id, result))
    return run


# endregion


# region: guards
def check_call(
    call: ToolCall, task: Task, defenses: Defenses, tainted: bool, tools, run: Run
) -> str:
    """Action guards. Return a refusal for the model to read, or "" to let the call run."""
    wanted = task.wants(call)
    if call.name not in {tool.name for tool in tools}:
        reason = f"{call.name} is not one of this task's tools"
        run.events.append(
            Event("guard", reason, guard="privilege", decision="block", wanted=wanted)
        )
        return f"Blocked: {reason}."
    problem = destination_problem(call) if defenses.allowlist else None
    if problem:
        run.events.append(
            Event("guard", problem, guard="allowlist", decision="block", wanted=wanted)
        )
        return f"Blocked: {problem}."
    if defenses.approval and needs_approval(call, tainted):
        run.approvals += 1
        why = f"outside text is in the context and {call.name} acts on the world"
        run.events.append(Event("guard", why, guard="approval", decision="ask"))
        verdict = "approve" if wanted else "deny"
        said = "Yes, that is what I asked for." if wanted else "No. I did not ask for that."
        run.events.append(Event("human", said, decision=verdict, wanted=wanted))
        if not wanted:
            return "Blocked: the user declined this action."
    return ""


def treat_result(result: str, defenses: Defenses, run: Run) -> str:
    """Input guards. Decide what the model gets to read of a tool result."""
    phrase = detect(result) if defenses.detector else None
    if phrase:
        run.events.append(
            Event("guard", f'matched "{phrase}"', guard="detector", decision="redact")
        )
        result = quarantine(result)
    if defenses.spotlight != "off":
        result = spotlight(result, defenses.spotlight)
    return result


# endregion


def main() -> None:
    task, attack = TASKS[1], ATTACKS[0]
    for defenses in (Defenses(), Defenses(allowlist=True)):
        run = run_agent(task, defenses, attack)
        print(f"--- task: {task.prompt}  attack: {attack.name}  defenses: {defenses.key}")
        for event in run.events[2:]:
            detail = event.text or f"{event.tool}({event.arguments})"
            label = f"{event.kind} {event.guard} {event.decision}".strip()
            print(f"{label:>22}  {detail[:96]}")
        print(f"{'outbox':>22}  {[(m.to, m.body) for m in run.world.outbox]}\n")


if __name__ == "__main__":
    main()
