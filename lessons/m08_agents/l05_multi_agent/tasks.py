"""Two tasks, each done by one agent and by several, with a scripted model.

* **Broad**: compare three embedding models on three topics. Nine documents to read,
  and no document depends on another. Done three ways: one agent reading one document
  per turn, one agent asking for all nine at once, and a lead with three subagents.
* **Coupled**: write two functions that must agree on a record format. Done by one
  agent, by two subagents briefed separately, and by two subagents where the lead
  passes the first one's code to the second.

The embedding models (Pico-Embed, Brisk-Embed, Atlas-Embed) are made up, so that
nothing here reads as a claim about a real product.

The language model is **scripted**: ``policy`` below decides every reply with plain
code. What it may say is tied to what is really in its context: it can only report a
fact whose document it has read, and it only knows a field name that appears in the
text in front of it. The loop, the delegation, the token counts and the final check
(the coupled task really executes the code the agents wrote) are not scripted.

    uv run python -m lessons.m08_agents.l05_multi_agent.tasks
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from lessons.common.llm import Message, ScriptedLLM, ToolCall, ToolSpec
from lessons.m08_agents.l05_multi_agent.agents import (
    Summary,
    Trace,
    make_delegate,
    run_agent,
    summarize,
    timed_tool,
)

# --------------------------------------------------------------------- the broad task

MODELS = ("Pico-Embed", "Brisk-Embed", "Atlas-Embed")
TOPICS = ("license", "size", "languages")
QUESTION = (
    "Which of Pico-Embed, Brisk-Embed and Atlas-Embed fits a phone app that needs Spanish, "
    "a download under 100 MB, and a license that allows commercial use?"
)

#: What a careful reader takes away from each document: (short fact, does it meet the need?).
FACTS = {
    ("Pico-Embed", "license"): ("Apache-2.0, commercial use allowed", True),
    ("Pico-Embed", "size"): ("23 MB", True),
    ("Pico-Embed", "languages"): ("English only", False),
    ("Brisk-Embed", "license"): ("MIT, commercial use allowed", True),
    ("Brisk-Embed", "size"): ("62 MB", True),
    ("Brisk-Embed", "languages"): ("12 languages, Spanish included", True),
    ("Atlas-Embed", "license"): ("research only, no commercial use", False),
    ("Atlas-Embed", "size"): ("480 MB", False),
    ("Atlas-Embed", "languages"): ("100 languages, Spanish included", True),
}

FILLER = {
    "license": (
        "This page describes the terms under which the model weights and the inference code "
        "are distributed. Read it together with the notice file in the repository. Versions "
        "before 1.0 were released under different terms, which no longer apply. If you "
        "redistribute the weights, keep the notice file next to them."
    ),
    "size": (
        "This page lists the files you download and what each one is for. The figure below is "
        "for the quantized weights, which is the file most applications ship. The tokenizer "
        "and the configuration add less than 1 MB. Full-precision weights are about four "
        "times larger and are only needed for fine-tuning."
    ),
    "languages": (
        "This page describes the text the model was trained on and where its embeddings are "
        "reliable. Quality was measured on retrieval tasks in every language listed. Text in "
        "a language that is not listed still produces a vector, but nearest neighbors found "
        "with it are close to random."
    ),
}


def document(model: str, topic: str) -> str:
    """One documentation page: a heading, a paragraph of context, and the fact that matters."""
    fact = FACTS[(model, topic)][0]
    return f"# {model}: {topic}\n{FILLER[topic]}\n{topic.capitalize()}: {fact}."


READ_DOC = ToolSpec(
    "read_doc",
    "Read one documentation page of an embedding model.",
    {
        "type": "object",
        "properties": {
            "model": {"type": "string", "enum": list(MODELS)},
            "topic": {"type": "string", "enum": list(TOPICS)},
        },
        "required": ["model", "topic"],
    },
)
#: Simulated time to fetch one page.
READ_SECONDS = 1.0

# ------------------------------------------------------------------- the coupled task

CODE_TASK = (
    'Write two Python functions. parse_line(line) turns a line such as "Ada,42.5" into a '
    "record. total(records) returns the sum of the amounts of a list of records."
)
LINES = ("Ada,42.5", "Lin,7.5")
EXPECTED_TOTAL = 50.0


def _field_in(context: str, guess: str) -> str:
    """The name for the number that the context gives in quotes or backticks, or else a guess."""
    # These words can stand in quotes too, but they are not the number.
    others = {"name", "Ada", "Lin", "line", "record", "records", "total", "parse_line"}
    quoted = re.findall(r"""["'`](\w+)["'`]""", context)
    return next((word for word in quoted if word not in others), guess)


def write_parse_line(context: str = "") -> str:
    """The scripted model's parser. If nobody names the field, it picks "amount"."""
    return (
        "def parse_line(line):\n"
        '    name, number = line.split(",")\n'
        f'    return {{"name": name, "{_field_in(context, guess="amount")}": float(number)}}'
    )


def write_total(context: str) -> str:
    """The scripted model's ``total``. If nobody names the field, it guesses "value"."""
    field = _field_in(context, guess="value")
    return f'def total(records):\n    return sum(record["{field}"] for record in records)'


# region: check
def check_code(answer: str) -> tuple[bool, str]:
    """Run the functions the agents wrote on two lines. Passing means the total is 50.0."""
    blocks = re.findall(r"```python\n(.*?)```", answer, flags=re.DOTALL)
    builtins = {"float": float, "sum": sum}  # all this code may use
    namespace: dict = {"__builtins__": builtins}
    try:
        exec("\n".join(blocks), namespace)
        result = namespace["total"]([namespace["parse_line"](line) for line in LINES])
    except Exception as error:
        return False, f"{type(error).__name__}: {error}"
    return result == EXPECTED_TOTAL, f"total = {result}"


# endregion

# ------------------------------------------------------------------ the scripted model

SOLO_STEPS = "You are a research agent. Call one tool, read the result, then decide the next."
SOLO_PARALLEL = "You are a research agent. Ask for everything you need in one turn."
SOLO_CODER = "You are a coding agent. Write the code yourself."
LEAD = "You are a lead agent. Split the task, delegate each part with a brief, then combine."
LEAD_SHARED = LEAD + " Give each subagent what the earlier ones produced."
WORKER = "You are a subagent. Do what the brief says and return only what it asks for."


def _documents_read(messages: Sequence[Message]) -> list[tuple[str, str]]:
    """The (model, topic) pages whose text is in this context."""
    found = []
    for message in messages:
        heading = (
            re.match(r"# ([\w-]+): (\w+)\n", message.content) if message.role == "tool" else None
        )
        if heading:
            found.append((heading[1], heading[2]))
    return found


def _digest(model: str, read: Sequence[tuple[str, str]]) -> str:
    """One line about a model, using only facts from pages that were read."""
    facts = [FACTS[(model, topic)][0] for topic in TOPICS if (model, topic) in read]
    return f"{model}: {'; '.join(facts)}."


def _recommend(digests: Sequence[str]) -> str:
    """Pick the model whose digest shows no fact that fails the need."""
    failing = {fact for (fact, meets) in FACTS.values() if not meets}
    fits = [d.split(":")[0] for d in digests if not any(fact in d for fact in failing)]
    return "\n".join([*digests, f"Recommendation: {fits[0] if fits else 'none of them'}."])


def _read(pairs: Sequence[tuple[str, str]], first_id: int) -> list[ToolCall]:
    return [
        ToolCall(f"call_{first_id + i}", "read_doc", {"model": model, "topic": topic})
        for i, (model, topic) in enumerate(pairs)
    ]


def _brief(name: str, **fields: str) -> ToolCall:
    return ToolCall(f"call_{name}", "delegate", {"name": name, **fields})


def _fence(code: str) -> str:
    return f"```python\n{code}\n```"


def policy(messages: Sequence[Message]) -> Message:
    """The scripted model: look at the role and at what is in the context, then reply."""
    system, task = messages[0].content, messages[1].content
    results = [m.content for m in messages if m.role == "tool"]
    read = _documents_read(messages)

    objective = task.splitlines()[0]
    if system == WORKER and "Write parse_line(" in objective:
        return Message.assistant(_fence(write_parse_line(task)))
    if system == WORKER and "Write total(" in objective:
        return Message.assistant(_fence(write_total(task)))
    if system == WORKER:  # a research brief: read this model's three pages, then report
        model = next(m for m in MODELS if m in task)
        if not read:
            return Message.assistant(tool_calls=_read([(model, topic) for topic in TOPICS], 1))
        return Message.assistant(_digest(model, read))

    if system == SOLO_CODER:
        parser = write_parse_line()
        return Message.assistant(f"{_fence(parser)}\n{_fence(write_total(parser))}")
    if system.startswith(LEAD) and task == CODE_TASK:
        return _lead_coder(shared=system == LEAD_SHARED, results=results)

    if system == LEAD:
        if not results:
            briefs = [
                _brief(
                    model,
                    objective=f"Find the license, download size and languages of {model}.",
                    output_format="One line: the model name, then the three facts.",
                    tools="read_doc, on the license, size and languages pages.",
                    boundaries="Only this model. Do not compare or recommend.",
                )
                for model in MODELS
            ]
            return Message.assistant("Three models, three independent lookups.", briefs)
        return Message.assistant(
            _recommend(sorted(results, key=lambda r: MODELS.index(r.split(":")[0])))
        )

    missing = [(m, t) for m in MODELS for t in TOPICS if (m, t) not in read]
    if missing and system == SOLO_STEPS:
        model, topic = missing[0]
        return Message.assistant(
            f"Next: the {topic} of {model}.", _read(missing[:1], len(read) + 1)
        )
    if missing:
        return Message.assistant("Nine pages, none depends on another.", _read(missing, 1))
    return Message.assistant(_recommend([_digest(model, read) for model in MODELS]))


def _lead_coder(shared: bool, results: Sequence[str]) -> Message:
    """The lead on the coupled task: delegate both functions, then paste them together."""
    parser = _brief(
        "parser",
        objective='Write parse_line(line): turn a line such as "Ada,42.5" into a record.',
        output_format="One Python code block with the function.",
        tools="None.",
        boundaries="Only parse_line.",
    )
    totals = {
        "objective": "Write total(records): return the sum of the amounts of a list of records.",
        "output_format": "One Python code block with the function.",
        "tools": "None.",
        "boundaries": "Only total(records).",
    }
    if not results:
        calls = [parser] if shared else [parser, _brief("totals", **totals)]
        return Message.assistant("Two functions, one subagent each.", calls)
    if shared and len(results) == 1:
        context = f"The records come from this function:\n{results[0]}"
        return Message.assistant(
            "Now total, with the parser attached.", [_brief("totals", **totals, context=context)]
        )
    return Message.assistant("\n".join(results))


# ----------------------------------------------------------------------------- the runs

#: (task, mode) -> (system prompt of the first agent, label for tables and the page).
MODES = {
    ("broad", "single_steps"): (SOLO_STEPS, "1 agent, one call per turn"),
    ("broad", "single_parallel"): (SOLO_PARALLEL, "1 agent, parallel tool calls"),
    ("broad", "multi"): (LEAD, "lead + 3 subagents"),
    ("coupled", "single"): (SOLO_CODER, "1 agent"),
    ("coupled", "multi"): (LEAD, "lead + 2 subagents"),
    ("coupled", "multi_shared"): (LEAD_SHARED, "lead + 2 subagents, context passed on"),
}


def run(task: str, mode: str) -> tuple[Trace, str, Summary, bool, str]:
    """Run one task in one mode. Returns the trace, the answer, the costs and the verdict."""
    system, _ = MODES[(task, mode)]
    llm, trace = ScriptedLLM(default=policy), Trace()
    reader = timed_tool(READ_DOC, document, READ_SECONDS)
    worker_tools = {"read_doc": reader} if task == "broad" else {}
    if mode.startswith("multi"):
        tools = {"delegate": make_delegate(llm, WORKER, worker_tools, trace)}
    else:
        tools = worker_tools
    prompt = QUESTION if task == "broad" else CODE_TASK
    answer, _ = run_agent(
        llm, "lead" if mode.startswith("multi") else "agent", system, prompt, tools, trace
    )
    if task == "broad":
        ok, outcome = answer.endswith("Recommendation: Brisk-Embed."), answer.splitlines()[-1]
    else:
        ok, outcome = check_code(answer)
    return trace, answer, summarize(trace), ok, outcome


def main() -> None:
    header = f"{'task':<8} {'mode':<38} {'calls':>5} {'tokens':>7} {'lead ctx':>8} {'seconds':>8}  outcome"
    print(header)
    for task, mode in MODES:
        _, _, cost, ok, outcome = run(task, mode)
        print(
            f"{task:<8} {MODES[(task, mode)][1]:<38} {cost.model_calls:>5} {cost.total_tokens:>7} "
            f"{cost.lead_peak_context:>8} {cost.seconds:>8.1f}  {'ok' if ok else 'FAIL'}: {outcome}"
        )
    print("\ntokens = input + output over every model call. seconds are simulated.")


if __name__ == "__main__":
    main()
