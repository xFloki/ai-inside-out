"""The agent loop: the from-scratch implementation.

An agent is a language model, a set of tools, and a loop. The model decides what to
do next, your code does it, the result goes back to the model, and this repeats until
the model says it is done. This file is that loop in the ReAct style (Yao et al.,
2022): the model writes a Thought, then an Action, and reads an Observation.

Everything travels as plain text here, so you can read exactly what the model reads.
Lesson m06/l04 shows the structured version of the same messages.

Run the demo from the repository root:

    uv run python -m lessons.m08_agents.l01_agent_loop.agent_loop
    AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B uv run python -m lessons.m08_agents.l01_agent_loop.agent_loop
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from lessons.common.llm import LLM, Message, ScriptedLLM, get_llm

# --------------------------------------------------------------------------- the prompt

# region: prompt
SYSTEM_TEMPLATE = """You are an agent that completes a task step by step, using tools.

Tools:
{tools}

Every reply is one Thought followed by either an Action or a Final Answer:

Thought: what you know so far and what you still need
Action: the name of one tool
Action Input: the arguments of the tool as a JSON object

After an Action you receive an Observation with the result. Only trust what you have
seen in an Observation: never guess the contents of a file or the result of a sum.
When the observations contain everything the task asks for, finish:

Thought: how the observations answer the task
Final Answer: the answer to the task

Example (a different folder):
Task: How many pages do the two longest books have together?
Thought: I need the list of books. I have not seen any file yet.
Action: list_files
Action Input: {{}}
Observation: books.csv
Thought: books.csv should have the page counts.
Action: read_file
Action Input: {{"path": "books.csv"}}
Observation: title,pages\nDune,612\nEmma,474\nUlysses,730
Thought: The two longest are Ulysses (730) and Dune (612). I add them with the tool.
Action: calculate
Action Input: {{"expression": "730 + 612"}}
Observation: 1342
Thought: The observation gives the sum.
Final Answer: The two longest books have 1342 pages together."""
# endregion


@dataclass(frozen=True)
class Tool:
    """Something the agent can do: a name, a one-line manual, and the function that does it."""

    name: str
    description: str
    run: Callable[..., str]


def system_prompt(tools: list[Tool]) -> str:
    return SYSTEM_TEMPLATE.format(tools="\n".join(f"- {t.name}: {t.description}" for t in tools))


# ------------------------------------------------------------------- reading the reply


@dataclass(frozen=True)
class Step:
    """One turn of the loop. ``action`` is ``None`` when the model gave its final answer."""

    thought: str
    action: str | None = None
    action_input: dict[str, Any] = field(default_factory=dict)
    final_answer: str | None = None
    observation: str | None = None
    raw: str = ""  # exactly what the model wrote
    input_tokens: int = 0  # how much the model had to read to take this step
    output_tokens: int = 0


# region: parse
THOUGHT = re.compile(r"Thought:\s*(.*?)(?=\n\s*(?:Action|Final Answer):|\Z)", re.DOTALL)
ACTION = re.compile(r"Action:\s*([\w.-]+)")
FINAL_ANSWER = re.compile(r"Final Answer:\s*(.*)", re.DOTALL)


def parse_step(text: str) -> Step:
    """Read the model's reply. Raises ``ValueError`` with a message the model can act on."""
    thought = THOUGHT.search(text)
    thought_text = thought.group(1).strip() if thought else ""
    action = ACTION.search(text)
    final = FINAL_ANSWER.search(text)
    if final and not action:
        return Step(thought_text, final_answer=final.group(1).strip(), raw=text)
    if not action:
        raise ValueError("Your reply had no 'Action:' line and no 'Final Answer:' line.")
    _, marker, after = text.partition("Action Input:")
    try:
        # Decode the first JSON value after the marker and ignore whatever follows it.
        action_input, _ = json.JSONDecoder().raw_decode(after.strip()) if marker else ({}, 0)
    except json.JSONDecodeError as error:
        raise ValueError(f"The Action Input was not valid JSON ({error.msg}).") from error
    if not isinstance(action_input, dict):
        raise ValueError("The Action Input must be a JSON object.")
    return Step(thought_text, action.group(1), action_input, raw=text)


# endregion

# ------------------------------------------------------------------------------ the loop


@dataclass
class Run:
    """Everything that happened: the task, each step, and how the run ended."""

    task: str
    steps: list[Step] = field(default_factory=list)
    answer: str | None = None
    outcome: str = "running"  # "answered" or "step_limit"


# region: act
def act(step: Step, tools: dict[str, Tool], max_chars: int = 600) -> str:
    """Run the step's action and return the observation. Errors become observations too."""
    if step.action not in tools:
        return f"Error: there is no tool named '{step.action}'. Tools: {', '.join(tools)}."
    try:
        result = str(tools[step.action].run(**step.action_input))
    except Exception as error:
        return f"Error: {error}"
    if len(result) > max_chars:  # a huge result would crowd everything else out of the context
        result = result[:max_chars] + f"… [cut, {len(result) - max_chars} more characters]"
    return result


# endregion


# region: loop
def run_agent(llm: LLM, task: str, tools: list[Tool], *, max_steps: int = 8) -> Run:
    """Think, act, observe, repeat: until a final answer or the step limit."""
    by_name = {t.name: t for t in tools}
    messages = [Message.system(system_prompt(tools)), Message.user(f"Task: {task}")]
    run = Run(task)
    for _ in range(max_steps):
        # Think: the model reads everything so far and writes its next move.
        # The stop sequence ends its turn before it can invent an observation itself.
        completion = llm.chat(messages, stop=["Observation:"], max_tokens=300)
        reply = completion.text.strip()
        messages.append(Message.assistant(reply))
        usage = {
            "input_tokens": completion.usage.input_tokens,
            "output_tokens": completion.usage.output_tokens,
        }
        try:
            step = parse_step(reply)
        except ValueError as error:
            step = Step(thought="", raw=reply)
            observation = f"Error: {error} Follow the format exactly."
        else:
            if step.final_answer is not None:
                run.steps.append(Step(**{**step.__dict__, **usage}))
                run.answer, run.outcome = step.final_answer, "answered"
                return run
            observation = act(step, by_name)  # Act: our code runs the tool.
        # Observe: the result becomes the next thing the model reads.
        messages.append(Message.user(f"Observation: {observation}"))
        run.steps.append(Step(**{**step.__dict__, **usage, "observation": observation}))
    run.outcome = "step_limit"
    return run


# endregion

# ------------------------------------------------------------- a small world to act in
#
# A pretend shop with five files. Small enough to read in a minute, big enough that the
# answer to a question is spread over several files and needs arithmetic.

FILES = {
    "README.md": (
        "Corner Bike Shop, shared folder.\n"
        "- prices.json: current price of every product, in euros\n"
        "- orders/march.csv and orders/april.csv: one line per order (date, product, quantity)\n"
        "- notes.md: Mara's notes"
    ),
    "prices.json": '{"helmet": 45, "bell": 8, "lock": 25, "pump": 19}',
    "orders/march.csv": (
        "date,product,quantity\n2026-03-02,helmet,2\n2026-03-09,bell,5\n"
        "2026-03-17,lock,1\n2026-03-28,helmet,1"
    ),
    "orders/april.csv": (
        "date,product,quantity\n2026-04-03,pump,3\n2026-04-11,lock,2\n2026-04-20,bell,10"
    ),
    "notes.md": (
        "- Pumps were out of stock all of March.\n"
        "- From May, helmets go up to 49 euros.\n"
        "- Ask Jo about the missing invoice for the April locks."
    ),
}


def list_files() -> str:
    return "\n".join(sorted(FILES))


def read_file(path: str) -> str:
    if path not in FILES:
        raise FileNotFoundError(f"no file named '{path}'. Use list_files to see what exists.")
    return FILES[path]


def calculate(expression: str) -> str:
    # The pattern admits digits and + - * / ( ) only, so eval cannot reach anything else.
    # "**" is refused because 9**9**9 would keep the machine busy for a very long time.
    if not re.fullmatch(r"[\d\s.+\-*/()]+", expression) or "**" in expression:
        raise ValueError("only numbers and + - * / ( ) are allowed.")
    return str(eval(expression, {"__builtins__": {}}))


SHOP_TOOLS = [
    Tool("list_files", "List the names of all files. Takes no arguments: {}", list_files),
    Tool("read_file", 'Read one file. Arguments: {"path": "<file name>"}', read_file),
    Tool(
        "calculate",
        'Do arithmetic. Arguments: {"expression": "<numbers and + - * / ( )>"}',
        calculate,
    ),
]

DEMO_TASK = "How much money did the shop take in March?"


def scripted_demo_llm() -> ScriptedLLM:
    """A stand-in model that plays one fixed run, so the demo needs no download."""
    return ScriptedLLM(
        [
            "Thought: I do not know which files exist yet.\nAction: list_files\nAction Input: {}",
            "Thought: March orders are in orders/march.csv.\n"
            'Action: read_file\nAction Input: {"path": "orders/march.csv"}',
            "Thought: 3 helmets, 5 bells and 1 lock were sold. I need their prices.\n"
            'Action: read_file\nAction Input: {"path": "prices.json"}',
            "Thought: Helmet 45, bell 8, lock 25.\n"
            'Action: calculate\nAction Input: {"expression": "3 * 45 + 5 * 8 + 1 * 25"}',
            "Thought: The total is 200 euros.\nFinal Answer: The shop took 200 euros in March.",
        ]
    )


def main() -> None:
    backend = os.environ.get("AIO_LLM", "scripted")
    llm = scripted_demo_llm() if backend == "scripted" else get_llm()
    print(f"model: {llm.model}\ntask:  {DEMO_TASK}\n")
    run = run_agent(llm, DEMO_TASK, SHOP_TOOLS)
    for number, step in enumerate(run.steps, start=1):
        print(f"step {number}  ({step.input_tokens} tokens read)")
        print(f"  thought:     {step.thought}")
        if step.action:
            print(f"  action:      {step.action}({json.dumps(step.action_input)})")
            print(f"  observation: {step.observation!r}")
    print(f"\noutcome: {run.outcome}\nanswer:  {run.answer}")


if __name__ == "__main__":
    main()
