"""Five ways to answer the same 22 questions with the same model, scored the same way.

uv run python -m lessons.m13_capstones.c02_research_agent.evaluate
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from lessons.common.llm import LLM
from lessons.m13_capstones.c02_research_agent.agent import Research
from lessons.m13_capstones.c02_research_agent.app import investigate
from lessons.m13_capstones.c02_research_agent.archive import Document, load_archive, search
from lessons.m13_capstones.c02_research_agent.report import Report, write_report

QUESTIONS = Path(__file__).parent / "questions.json"


@dataclass(frozen=True)
class Question:
    id: str
    question: str
    keys: list[list[str]]  # each inner list: one fact, in the spellings we accept
    hops: int  # documents needed; 0 means the archive has no answer
    wrong: list[str] = field(default_factory=list)  # a false claim that spoils a right key


@dataclass(frozen=True)
class System:
    id: str
    label: str
    forgiving: bool = True  # the second version of the tools
    guard: bool = True  # the loop takes one call at a time and refuses repeats
    agent: bool = True


SYSTEMS = [
    System("one_shot", "One search, no agent", agent=False),
    System("first", "Agent, first version", forgiving=False, guard=False),
    System("tools", "Agent, kinder tools", guard=False),
    System("guard", "Agent, stricter loop", forgiving=False),
    System("both", "Agent, both changes"),
]


@dataclass
class Result:
    question: Question
    run: Research
    report: Report
    correct: bool


def load_questions() -> list[Question]:
    return [Question(**q) for q in json.loads(QUESTIONS.read_text(encoding="utf-8"))]


# region: score
def is_correct(question: Question, report: Report) -> bool:
    """Every key fact is in the answer; or the system admits that the archive has none."""
    if not question.keys:
        return not report.found
    text = report.answer.lower()
    if any(claim in text for claim in question.wrong):
        return False
    return all(any(spelling in text for spelling in fact) for fact in question.keys)


# endregion


def one_shot(question: str, documents: dict[str, Document]) -> Research:
    """The RAG baseline: search once with the question and hand over the top 3 documents."""
    run = Research(question, outcome="done")
    run.notes = [(document.id, document.text) for document, _ in search(question, documents)]
    return run


def evaluate(
    system: System,
    llm: LLM,
    questions: list[Question],
    on_result: Callable[[Result], None] = lambda result: None,
) -> list[Result]:
    documents = load_archive()
    results = []
    for question in questions:
        if system.agent:
            run, report = investigate(
                llm, question.question, forgiving=system.forgiving, guard=system.guard
            )
        else:
            run = one_shot(question.question, documents)
            report = write_report(llm, question.question, run.notes, documents)
        result = Result(question, run, report, is_correct(question, report))
        results.append(result)
        on_result(result)
    return results


def main() -> None:
    from lessons.m13_capstones.c02_research_agent.recorded import RecordedLLM

    questions = load_questions()
    print(f"{'':<22}{'one doc':>9}{'two docs':>10}{'no answer':>11}{'all':>8}{'turns':>7}")
    for system in SYSTEMS:
        results = evaluate(system, RecordedLLM(), questions)
        cells = []
        for hops in (1, 2, 0):
            group = [r.correct for r in results if r.question.hops == hops]
            cells.append(f"{sum(group)}/{len(group)}")
        cells.append(f"{sum(r.correct for r in results)}/{len(results)}")
        turns = sum(r.run.turns for r in results) / len(results)
        one, two, none, total = cells
        print(f"{system.label:<22}{one:>9}{two:>10}{none:>11}{total:>8}{turns:>7.1f}")


if __name__ == "__main__":
    main()
