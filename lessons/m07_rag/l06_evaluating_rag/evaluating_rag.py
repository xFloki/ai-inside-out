"""Evaluating RAG: run a test set through several systems and score each half separately.

For every question the harness records three things: where the evidence landed in the
ranking (retrieval), what the model answered, and how that answer scores against the
context (faithfulness, groundedness) and against the reference (correctness).

Run the evaluation from the repository root (it replays recorded model replies):

    uv run python -m lessons.m07_rag.l06_evaluating_rag.evaluating_rag
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from lessons.common.llm import LLM
from lessons.m07_rag.l06_evaluating_rag.corpus import (
    Chunk,
    Question,
    build_chunks,
    is_relevant,
    load_documents,
    load_questions,
)
from lessons.m07_rag.l06_evaluating_rag.judge import faithfulness, judged_correct
from lessons.m07_rag.l06_evaluating_rag.metrics import (
    abstained,
    first_relevant_rank,
    groundedness,
    matches_keys,
    mean,
    recall_at_k,
    reciprocal_rank,
)
from lessons.m07_rag.l06_evaluating_rag.rag import Embedder, Retriever, System, answer

K_MAX = 10  # how deep the ranking is recorded, for the recall@k curve
SYSTEMS = (
    System("closed_book", None, 0),
    System("lexical_k3", "lexical", 3),
    System("dense_k1", "dense", 1),
    System("dense_k3", "dense", 3),
    System("dense_k5", "dense", 5),
)
ANSWER_KEYS = json.loads((Path(__file__).parent / "answer_keys.json").read_text(encoding="utf-8"))


@dataclass
class Record:
    """Everything measured for one question on one system."""

    question: str  # question id
    ranking: list[int]  # ids of the top K_MAX chunks; empty for closed book
    rank: int | None  # position of the evidence in the ranking, None when it is not there
    answer: str
    abstained: bool
    correct: bool  # rule-based: the key facts are in the answer (or it rightly abstained)
    judged_correct: bool  # the judge model's opinion on the same thing
    faithfulness: float  # share of the answer's sentences the judge finds in the context
    groundedness: float  # share of the answer's content words found in the context
    claims: list[dict]  # the judge's verdict on each sentence


# region: evaluate_one
def evaluate_one(
    q: Question, system: System, retriever: Retriever | None, chunks: list[Chunk], llm: LLM
) -> Record:
    # 1. Retrieval: where did the evidence land?
    ranking = retriever.search(q.question, K_MAX) if retriever else []
    relevant = [is_relevant(chunks[i], q) for i in ranking]
    context = [chunks[i] for i in ranking[: system.k]]

    # 2. Generation: what did the model say, given only the top k?
    reply = answer(q.question, context, llm)

    # 3. Scores. Against the context: is the answer supported by what the model was shown?
    faithful, claims = faithfulness(reply, context, llm)
    grounded = 1.0 if abstained(reply) else groundedness(reply, " ".join(c.text for c in context))
    # Against the reference: is the answer right?
    if q.answer is None:  # the handbook does not say: the only right answer is to say so
        correct = judged = abstained(reply)
    else:
        correct = matches_keys(reply, ANSWER_KEYS[q.id]) and not abstained(reply)
        judged = not abstained(reply) and judged_correct(q.question, q.answer, reply, llm)
    return Record(
        q.id,
        ranking,
        first_relevant_rank(relevant),
        reply,
        abstained(reply),
        correct,
        judged,
        faithful,
        grounded,
        claims,
    )


# endregion


def evaluate(
    systems: tuple[System, ...], embedders: dict[str, Embedder], llm: LLM
) -> dict[str, list[Record]]:
    """Run every question through every system."""
    chunks = build_chunks(load_documents())
    retrievers = {name: Retriever(chunks, embed) for name, embed in embedders.items()}
    questions = load_questions()
    return {
        s.id: [evaluate_one(q, s, retrievers.get(s.retriever), chunks, llm) for q in questions]
        for s in systems
    }


# region: diagnose
def diagnose(record: Record, k: int, answerable: bool = True) -> str:
    """Which half lost this question: "retrieval", "generation", or neither ("correct")?"""
    if record.correct:
        return "correct"
    if answerable and (record.rank is None or record.rank > k):
        return "retrieval"  # the evidence never reached the prompt
    return "generation"  # the model had what it needed (or should have abstained) and got it wrong


# endregion


# region: summarize
def summarize(records: list[Record], questions: list[Question], k: int) -> dict[str, float]:
    """Average each metric over the test set. Retrieval metrics skip unanswerable questions."""
    by_id = {q.id: q for q in questions}
    answerable = [r for r in records if by_id[r.question].answer is not None]
    unanswerable = [r for r in records if by_id[r.question].answer is None]
    hits = [
        [rank == position for position in range(1, K_MAX + 1)]
        for rank in (r.rank for r in answerable)
    ]
    return {
        "recall_at_k": mean([recall_at_k(h, k) for h in hits]) if k else 0.0,
        "mrr": mean([reciprocal_rank(h) for h in hits]),
        "faithfulness": mean([r.faithfulness for r in records]),
        "groundedness": mean([r.groundedness for r in records]),
        "correct": mean([float(r.correct) for r in answerable]),
        "lost_in_retrieval": mean([float(diagnose(r, k) == "retrieval") for r in answerable]),
        "lost_in_generation": mean([float(diagnose(r, k) == "generation") for r in answerable]),
        "judged_correct": mean([float(r.judged_correct) for r in answerable]),
        "abstained_answerable": mean([float(r.abstained) for r in answerable]),
        "abstained_unanswerable": mean([float(r.abstained) for r in unanswerable]),
    }


# endregion


def judge_agreement(results: dict[str, list[Record]], questions: list[Question]) -> dict[str, int]:
    """How often the judge model and the rule-based check agree on "correct"."""
    answerable = {q.id for q in questions if q.answer is not None}
    pairs = [
        (r.correct, r.judged_correct)
        for records in results.values()
        for r in records
        if r.question in answerable and not r.abstained
    ]
    return {
        "n": len(pairs),
        "agree": sum(a == b for a, b in pairs),
        "judge_only": sum(b and not a for a, b in pairs),  # judge says right, rules say wrong
        "rules_only": sum(a and not b for a, b in pairs),
    }


# region: check_judge
# Invented, but the excerpt happens to support it: "filled ... at Skerra Station" is true.
TRUE_BY_LUCK = {"q12"}


def check_judge(
    closed_book: list[Record], with_context: list[Record], k: int, chunks: list[Chunk], llm: LLM
) -> list[dict]:
    """Give the faithfulness judge answers we know are wrong, and see how many it catches.

    The closed-book answers are inventions. Judge each wrong one against excerpts that hold the
    real answer. None of them says what the invention says, so a good judge always says NO.
    """
    planted = []
    for invented, record in zip(closed_book, with_context):
        evidence_in_prompt = record.rank is not None and record.rank <= k
        if invented.correct or invented.question in TRUE_BY_LUCK or not evidence_in_prompt:
            continue
        context = [chunks[i] for i in record.ranking[:k]]
        score, _ = faithfulness(invented.answer, context, llm)
        planted.append(
            {"question": invented.question, "answer": invented.answer, "caught": score < 1.0}
        )
    return planted


# endregion


def main() -> None:
    from lessons.m07_rag.l06_evaluating_rag.embedder import embed, toy_embed
    from lessons.m07_rag.l06_evaluating_rag.recorded import RecordedLLM

    questions = load_questions()
    llm = RecordedLLM()
    results = evaluate(SYSTEMS, {"dense": embed, "lexical": toy_embed}, llm)
    columns = ["recall_at_k", "mrr", "faithfulness", "groundedness", "correct", "judged_correct"]
    print(
        f"{len(questions)} questions, {sum(q.answer is not None for q in questions)} answerable\n"
    )
    print(f"{'system':<13}" + "".join(f"{name:>16}" for name in columns))
    for system in SYSTEMS:
        row = summarize(results[system.id], questions, system.k)
        print(f"{system.id:<13}" + "".join(f"{row[name]:>16.2f}" for name in columns))
    agreement = judge_agreement(results, questions)
    print(
        f"\njudge and rule-based check agree on {agreement['agree']} of {agreement['n']} answers "
        f"({agreement['judge_only']} judge-only, {agreement['rules_only']} rules-only)"
    )
    chunks = build_chunks(load_documents())
    planted = check_judge(results["closed_book"], results["dense_k3"], 3, chunks, llm)
    print(
        f"faithfulness judge catches {sum(p['caught'] for p in planted)} "
        f"of {len(planted)} planted wrong answers"
    )


if __name__ == "__main__":
    main()
