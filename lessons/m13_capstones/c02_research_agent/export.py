"""Export the data that the "A research agent" page shows.

    uv run python -m lessons.m13_capstones.c02_research_agent.export

Writes to web/public/data/m13_capstones/c02_research_agent/:

* ``runs.json``: every recorded run of the finished agent, step by step, and the archive.
* ``scores.json``: for the five systems and all questions, the answer and whether it is right.

The model's replies come from the recording (see ``recorded.py``), the servers really run.
Running it twice gives identical files.
"""

from __future__ import annotations

import re
from typing import Any

from lessons.common.export import write_json
from lessons.common.llm import INVALID_ARGUMENTS_KEY
from lessons.common.seeds import seed_everything
from lessons.m13_capstones.c02_research_agent.agent import NOT_YET, Step
from lessons.m13_capstones.c02_research_agent.archive import Document, load_archive
from lessons.m13_capstones.c02_research_agent.evaluate import (
    SYSTEMS,
    Result,
    evaluate,
    load_questions,
)
from lessons.m13_capstones.c02_research_agent.recorded import RecordedLLM
from lessons.m13_capstones.c02_research_agent.report import passage

LESSON = "m13_capstones/c02_research_agent"
SEED = 0
AGENT = "both"  # the finished agent, whose runs the page replays


def step_for_page(step: Step) -> dict[str, Any]:
    """The text of an opened document is left out: the page has the whole archive."""
    out: dict[str, Any] = {"turn": step.turn, "tool": step.tool, "status": step.status}
    out["arguments"] = {k: v for k, v in step.arguments.items() if k != INVALID_ARGUMENTS_KEY}
    if step.tool == "search_archive" and step.status == "ok":
        found = re.findall(r"^id: (.+)\n.*\nmatch: (.+)$", step.result, flags=re.MULTILINE)
        out["hits"] = [{"id": id, "match": match} for id, match in found]
        if not found:
            out["result"] = step.result
    elif step.tool != "read_document" or step.status != "ok":
        out["result"] = step.result
    return out


def run_for_page(result: Result, documents: dict[str, Document]) -> dict[str, Any]:
    run, steps = result.run, [step_for_page(step) for step in result.run.steps]
    acted = {step.turn for step in run.steps}
    for turn in range(1, run.turns + 1):  # a turn without a call is the model writing DONE
        if turn not in acted:
            last = turn == run.turns and run.outcome == "done"
            done = {"turn": turn, "tool": "done", "status": "ok" if last else "back"}
            steps.append(done | {"arguments": {}} | ({} if last else {"result": NOT_YET}))
    return {
        "id": result.question.id,
        "question": result.question.question,
        "hops": result.question.hops,
        "steps": sorted(steps, key=lambda step: step["turn"]),
        "notes": [
            {"id": id, "quote": quote, "passage": passage(documents[id], quote)}
            for id, quote in run.notes
        ],
        "outcome": run.outcome,
        "answer": result.report.answer,
        "cited": result.report.cited,
        "correct": result.correct,
    }


def build(llm: RecordedLLM) -> tuple[dict, dict]:
    questions = load_questions()
    results = {system.id: evaluate(system, llm, questions) for system in SYSTEMS}
    archive = load_archive()
    documents = {
        d.id: {"title": d.title, "kind": d.kind, "date": d.date, "text": d.text}
        for d in archive.values()
    }
    runs = {
        "llm": llm.model,
        "documents": documents,
        "runs": [run_for_page(result, archive) for result in results[AGENT]],
    }
    scores = {
        "llm": llm.model,
        "questions": [{"id": q.id, "question": q.question, "hops": q.hops} for q in questions],
        "systems": [
            {
                "id": system.id,
                "label": system.label,
                "calls": sum(r.run.turns for r in results[system.id]) / len(questions),
                "input_tokens": sum(r.run.input_tokens for r in results[system.id])
                / len(questions),
                "results": {
                    r.question.id: {
                        "correct": r.correct,
                        "answer": r.report.answer,
                        "calls": r.run.turns,
                        "notes": len(r.run.notes),
                    }
                    for r in results[system.id]
                },
            }
            for system in SYSTEMS
        ],
    }
    return runs, scores


def main() -> None:
    seed_everything(SEED)
    runs, scores = build(RecordedLLM())
    write_json(LESSON, "runs", runs, seed=SEED)
    write_json(LESSON, "scores", scores, seed=SEED, digits=5)
    print(f"wrote runs.json and scores.json for {LESSON}")


if __name__ == "__main__":
    main()
