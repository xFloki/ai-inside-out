"""A language model as the judge: is this answer supported, and is it right?

Faithfulness asks about the answer and the **context**: does every sentence of the answer
follow from the chunks the model was shown? Correctness asks about the answer and the
**reference**: does it say the same thing as the answer written by a person?

A judge is a model too, and it makes mistakes. ``evaluating_rag.py`` measures how often
this one agrees with a rule-based check.
"""

from __future__ import annotations

from collections.abc import Sequence

from lessons.common.llm import LLM
from lessons.m07_rag.l06_evaluating_rag.corpus import Chunk
from lessons.m07_rag.l06_evaluating_rag.metrics import abstained, split_claims
from lessons.m07_rag.l06_evaluating_rag.rag import format_context

# region: faithfulness
SUPPORT_PROMPT = (
    "Excerpts:\n{context}\n\nStatement: {claim}\n\n"
    "Do the excerpts state everything the statement says? Answer with one word: YES or NO."
)


def claim_supported(claim: str, context: Sequence[Chunk], llm: LLM) -> bool:
    prompt = SUPPORT_PROMPT.format(context=format_context(context), claim=claim)
    return llm.complete(prompt, max_tokens=3).strip().upper().startswith("YES")


def faithfulness(answer: str, context: Sequence[Chunk], llm: LLM) -> tuple[float, list[dict]]:
    """Share of the answer's sentences that the context supports, and the verdict on each.

    Saying "the handbook does not say" claims nothing about the station, so it is faithful.
    With no context at all, nothing can be supported.
    """
    if abstained(answer):
        return 1.0, []
    claims = split_claims(answer)
    if not context:
        return 0.0, [{"claim": c, "supported": False} for c in claims]
    verdicts = [{"claim": c, "supported": claim_supported(c, context, llm)} for c in claims]
    return sum(v["supported"] for v in verdicts) / len(verdicts), verdicts


# endregion


# region: correctness
CORRECT_PROMPT = (
    "Question: {question}\nReference answer: {reference}\nStudent answer: {answer}\n\n"
    "Does the student answer give the same fact as the reference answer? "
    "Answer with one word: YES or NO."
)


def judged_correct(question: str, reference: str, answer: str, llm: LLM) -> bool:
    prompt = CORRECT_PROMPT.format(question=question, reference=reference, answer=answer)
    return llm.complete(prompt, max_tokens=3).strip().upper().startswith("YES")


# endregion
