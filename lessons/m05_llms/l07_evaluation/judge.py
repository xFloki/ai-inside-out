"""Scoring free-text answers: exact match, and a language model as the judge.

Multiple choice is easy to score. Free text is not: "Paris", "It's Paris." and
"The capital is Paris, of course" are all right. This file shows the two usual
ways out and why the second needs checking itself.

    uv run python -m lessons.m05_llms.l07_evaluation.judge
"""

from __future__ import annotations

import re
import string

from lessons.common.llm import LLM, Message, ScriptedLLM, get_llm

JUDGE_SYSTEM = (
    "You grade answers. Compare the answer with the reference. "
    "Reply with one word: CORRECT or INCORRECT."
)


# region: exact
def normalize(text: str) -> str:
    """Lowercase, drop punctuation and articles, squeeze spaces."""
    text = text.lower().translate(str.maketrans("", "", string.punctuation))
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def exact_match(answer: str, reference: str) -> bool:
    """Strict: the normalized answer is the normalized reference."""
    return normalize(answer) == normalize(reference)


def contains_match(answer: str, reference: str) -> bool:
    """Lenient: the reference appears somewhere in the answer."""
    return normalize(reference) in normalize(answer)


# endregion


# region: judge
def judge(llm: LLM, question: str, reference: str, answer: str) -> bool:
    """Ask a language model whether ``answer`` agrees with ``reference``."""
    prompt = f"Question: {question}\nReference: {reference}\nAnswer: {answer}\nVerdict:"
    reply = llm.chat([Message.system(JUDGE_SYSTEM), Message.user(prompt)], max_tokens=5)
    verdict = reply.text.strip().upper()
    return verdict.startswith("CORRECT")


def judge_agreement(verdicts: list[bool], human_labels: list[bool]) -> float:
    """Share of answers where the judge and a person agree. Measure this before trusting a judge."""
    return sum(v == h for v, h in zip(verdicts, human_labels)) / len(verdicts)


# endregion

# Six answers to "What is the capital of France?", with the label a person would give.
EXAMPLES = [
    ("Paris", True),
    ("It's Paris.", True),
    ("The capital of France is Paris, on the Seine.", True),
    ("Lyon", False),
    ("Paris is a large city, but the capital is Marseille.", False),
    ("I am not sure.", False),
]


def main() -> None:
    question, reference = "What is the capital of France?", "Paris"
    llm = get_llm()
    if isinstance(llm, ScriptedLLM):
        # No real model configured: a scripted judge that gives the verdicts a careful
        # grader would, so the demo runs offline. Set AIO_LLM=local for a real one.
        llm = ScriptedLLM(["CORRECT", "CORRECT", "CORRECT", "INCORRECT", "INCORRECT", "INCORRECT"])
        print("judge: scripted (set AIO_LLM=local to use a real model)\n")
    print(f"{'answer':52s} human  exact  contains  judge")
    verdicts = []
    for answer, human in EXAMPLES:
        verdicts.append(judge(llm, question, reference, answer))
        print(
            f"{answer:52s} {human!s:5s}  {exact_match(answer, reference)!s:5s}  "
            f"{contains_match(answer, reference)!s:8s}  {verdicts[-1]!s}"
        )
    labels = [human for _, human in EXAMPLES]
    exact = [exact_match(a, reference) for a, _ in EXAMPLES]
    contains = [contains_match(a, reference) for a, _ in EXAMPLES]
    print(
        f"\nagreement with the human labels: exact {judge_agreement(exact, labels):.0%}, "
        f"contains {judge_agreement(contains, labels):.0%}, judge {judge_agreement(verdicts, labels):.0%}"
    )


if __name__ == "__main__":
    main()
