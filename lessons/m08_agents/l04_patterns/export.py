"""Export the data that the "Agent patterns" page shows.

    uv run python -m lessons.m08_agents.l04_patterns.export

Writes patterns.json to web/public/data/m08_agents/l04_patterns/. Running it twice
gives identical files. For each pattern: its flow diagram (nodes with a column and a
row, and edges) and one recorded run per input, with every model call and every
decision taken in code, in order.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l04_patterns.tasks import CASES, run_case
from lessons.m08_agents.l04_patterns.tracing import BASE_SECONDS, SECONDS_PER_TOKEN, summarize

LESSON = "m08_agents/l04_patterns"
SEED = 0


def node(node_id: str, label: str, kind: str, col: float, row: float) -> dict:
    """One box of a flow diagram. ``kind`` is input, llm, code or output."""
    return {"id": node_id, "label": label, "kind": kind, "col": col, "row": row}


def edges(*pairs: str) -> list[dict]:
    """Edges written as "from>to" or "from>to:label"."""
    out = []
    for pair in pairs:
        ends, _, label = pair.partition(":")
        source, target = ends.split(">")
        out.append({"from": source, "to": target, "label": label})
    return out


#: The diagrams. Node ids of kind llm and code are the node names used in patterns.py.
PATTERNS = {
    "chain": {
        "title": "Prompt chaining",
        "decided_by": "Your code. The steps and their order are fixed.",
        "when_to_use": "The task splits cleanly into the same steps every time.",
        "nodes": [
            node("in", "Changelog", "input", 0, 0),
            node("summarize", "Summarize", "llm", 1, 0),
            node("gate", "Gate", "code", 2, 0),
            node("draft", "Draft", "llm", 3, 0),
            node("translate", "Translate", "llm", 4, 0),
            node("out", "Announcement", "output", 5, 0),
            node("stop", "Stop", "output", 2, 1),
        ],
        "edges": edges(
            "in>summarize", "summarize>gate", "gate>draft:pass", "gate>stop:fail",
            "draft>translate", "translate>out",
        ),
    },
    "route": {
        "title": "Routing",
        "decided_by": "The model picks a branch. Your code wrote the branches.",
        "when_to_use": "Inputs fall into kinds that are better handled by different prompts.",
        "nodes": [
            node("in", "Ticket", "input", 0, 1),
            node("classify", "Classify", "llm", 1, 1),
            node("dispatch", "Dispatch", "code", 2, 1),
            node("billing", "Billing", "llm", 3, 0),
            node("technical", "Technical", "llm", 3, 1),
            node("general", "General", "llm", 3, 2),
            node("out", "Reply", "output", 4, 1),
        ],
        "edges": edges(
            "in>classify", "classify>dispatch", "dispatch>billing", "dispatch>technical",
            "dispatch>general", "billing>out", "technical>out", "general>out",
        ),
    },
    "sections": {
        "title": "Parallelization: sectioning",
        "decided_by": "Your code. The same independent calls run every time.",
        "when_to_use": "The parts do not need each other's answers.",
        "nodes": [
            node("in", "Function", "input", 0, 1),
            node("security", "Security", "llm", 1, 0),
            node("performance", "Performance", "llm", 1, 1),
            node("correctness", "Correctness", "llm", 1, 2),
            node("combine", "Combine", "code", 2, 1),
            node("out", "Review", "output", 3, 1),
        ],
        "edges": edges(
            "in>security", "in>performance", "in>correctness", "security>combine",
            "performance>combine", "correctness>combine", "combine>out",
        ),
    },
    "vote": {
        "title": "Parallelization: voting",
        "decided_by": "Your code counts the votes. The models only answer yes or no.",
        "when_to_use": "One opinion is not reliable enough and a wrong answer is costly.",
        "nodes": [
            node("in", "Comment", "input", 0, 1),
            node("voter_1", "Rules", "llm", 1, 0),
            node("voter_2", "Strict", "llm", 1, 1),
            node("voter_3", "Lenient", "llm", 1, 2),
            node("tally", "Tally", "code", 2, 1),
            node("out", "Decision", "output", 3, 1),
        ],
        "edges": edges(
            "in>voter_1", "in>voter_2", "in>voter_3", "voter_1>tally", "voter_2>tally",
            "voter_3>tally", "tally>out",
        ),
    },
    "orchestrate": {
        "title": "Orchestrator-workers",
        "decided_by": "The model decides how many workers run and what each does.",
        "when_to_use": "You cannot know the subtasks before you see the input.",
        "nodes": [
            node("in", "Request", "input", 0, 1.5),
            node("orchestrator", "Orchestrator", "llm", 1, 1.5),
            node("plan", "Read plan", "code", 2, 1.5),
            node("worker_1", "Worker 1", "llm", 3, 0),
            node("worker_2", "Worker 2", "llm", 3, 1),
            node("worker_3", "Worker 3", "llm", 3, 2),
            node("worker_4", "Worker 4", "llm", 3, 3),
            node("synthesize", "Synthesize", "llm", 4, 1.5),
            node("out", "Document", "output", 5, 1.5),
        ],
        "edges": edges(
            "in>orchestrator", "orchestrator>plan", "plan>worker_1", "plan>worker_2",
            "plan>worker_3", "plan>worker_4", "worker_1>synthesize", "worker_2>synthesize",
            "worker_3>synthesize", "worker_4>synthesize", "synthesize>out",
        ),
    },
    "evaluate": {
        "title": "Evaluator-optimizer",
        "decided_by": "The evaluator decides when to stop. Your code caps the rounds.",
        "when_to_use": "You can state what good looks like, and revising helps.",
        "nodes": [
            node("in", "Brief", "input", 0, 0),
            node("generate", "Generate", "llm", 1, 0),
            node("evaluate", "Evaluate", "llm", 2, 0),
            node("check", "Check", "code", 3, 0),
            node("out", "Text", "output", 4, 0),
            node("stop", "Last draft", "output", 4, 1),
        ],
        "edges": edges(
            "in>generate", "generate>evaluate", "evaluate>check", "check>out:PASS",
            "check>generate:revise", "check>stop:round cap",
        ),
    },
}  # fmt: skip


def build() -> dict:
    """Run every pattern on every input and attach the runs to the diagrams."""
    patterns = []
    for pattern_id, diagram in PATTERNS.items():
        runs = []
        for case in CASES[pattern_id][1]:
            run = run_case(pattern_id, case)
            cost = summarize(run.events)
            steps = [
                {k: v for k, v in asdict(e).items() if v not in ("", None)} for e in run.events
            ]
            runs.append(
                {
                    "id": run.case,
                    "label": run.label,
                    "input": run.input,
                    "steps": steps,
                    "result": run.result,
                    "outcome": run.outcome,
                    # Which pill the run ends at: a gate or a round cap leads to "stop".
                    "end": "stop" if run.outcome.startswith(("stopped", "not accepted")) else "out",
                    "summary": {
                        "calls": cost.calls,
                        "tokens": cost.tokens,
                        "seconds": cost.seconds,
                    },
                }
            )
        patterns.append({"id": pattern_id, **diagram, "runs": runs})
    clock = {"base_seconds": BASE_SECONDS, "seconds_per_token": SECONDS_PER_TOKEN}
    return {"clock": clock, "patterns": patterns}


def main() -> None:
    seed_everything(SEED)
    path = write_json(LESSON, "patterns", build(), seed=SEED, digits=4)
    print(f"wrote {path} ({path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
