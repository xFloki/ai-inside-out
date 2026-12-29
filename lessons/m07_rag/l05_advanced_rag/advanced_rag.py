"""Advanced RAG: three patterns on top of the basic pipeline, compared on the same questions.

The basic pipeline embeds the question and returns the nearest chunks. It fails in three
typical ways, and each pattern here changes one part of the pipeline to fix one of them:

* HyDE changes the **query**: search with a made-up answer instead of the question.
* Contextual retrieval changes the **index**: give each chunk a line that says where it is from.
* Multi-hop retrieval changes the **loop**: read what the first search found, then search again.

Run the comparison from the repository root:

    uv run python -m lessons.m07_rag.l05_advanced_rag.advanced_rag
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import numpy as np

from lessons.common.llm import LLM
from lessons.m07_rag.l05_advanced_rag.corpus import (
    Chunk,
    Document,
    Question,
    build_chunks,
    hops_found,
    load_documents,
    load_questions,
)

Embedder = Callable[[Sequence[str]], np.ndarray]
K = 5
PATTERNS = ("baseline", "hyde", "contextual", "multi_hop")


# region: index
class Index:
    """Chunks and one vector per chunk. ``texts`` is what gets embedded for each chunk."""

    def __init__(self, chunks: list[Chunk], texts: Sequence[str], embed: Embedder) -> None:
        self.chunks = chunks
        self.embed = embed
        self.vectors = embed(texts)  # (n_chunks, dim), unit length

    def search(self, query: str, k: int = K) -> list[tuple[int, float]]:
        """The ``k`` chunks most similar to ``query``, as (chunk id, cosine similarity)."""
        scores = self.vectors @ self.embed([query])[0]  # (n_chunks,)
        top = np.argsort(-scores, kind="stable")[:k]
        return [(int(i), float(scores[i])) for i in top]


# endregion


@dataclass
class Retrieval:
    """What one pattern did for one question."""

    results: list[tuple[int, float]]  # (chunk id, score), best first
    queries: list[str]  # every text that was embedded and searched with
    steps: list[dict] = field(default_factory=list)  # multi-hop only: what each search found


def baseline(question: str, index: Index, k: int = K) -> Retrieval:
    return Retrieval(index.search(question, k), [question])


# region: hyde
HYDE_SYSTEM = (
    "You write short passages in the style of a staff handbook for a marine research station "
    "on a small island."
)
HYDE_PROMPT = (
    "Write the two sentences of the handbook that answer this question. You do not know the "
    "real answer: invent plausible details. Write only the two sentences.\n\nQuestion: {question}"
)


def hyde(question: str, index: Index, llm: LLM, k: int = K) -> Retrieval:
    """Hypothetical document embeddings: search with a made-up answer, not with the question."""
    passage = llm.complete(HYDE_PROMPT.format(question=question), system=HYDE_SYSTEM, max_tokens=80)
    return Retrieval(index.search(passage, k), [passage])


# endregion


# region: contextual
CONTEXT_PROMPT = (
    "<document>\n{page}\n</document>\n\n"
    "Here is the chunk we want to situate within the whole document:\n<chunk>\n{chunk}\n</chunk>\n\n"
    "Give a short succinct context to situate this chunk within the overall document, for the "
    "purpose of improving search retrieval of the chunk. Name the subject that the chunk talks "
    "about. Answer only with the succinct context, in one sentence of at most 25 words."
)


def write_context(chunk: Chunk, page: Document, llm: LLM) -> str:
    """One sentence that puts back what the chunk lost when it was cut out of its page."""
    return llm.complete(CONTEXT_PROMPT.format(page=page.text, chunk=chunk.text), max_tokens=45)


def contextual_texts(chunks: list[Chunk], documents: list[Document], llm: LLM) -> list[str]:
    """The text to embed for every chunk: its context sentence, then the chunk itself."""
    pages = {d.id: d for d in documents}
    return [f"{write_context(c, pages[c.doc], llm)} {c.text}" for c in chunks]


# endregion


# region: follow_up_prompt
FOLLOW_UP_PROMPT = """You help a search system answer questions from a handbook. You see a question \
and the notes found so far. Decide what to search for next.

Example 1
Question: What is the phone number of the person who approves holidays?
Notes:
- Holidays are approved by the office manager.
- The office closes at 17:00.
Next search: who is the office manager and what is their phone number

Example 2
Question: When does the library open?
Notes:
- The library opens at 9:00 on weekdays.
Next search: DONE

Now the real one. Write DONE only if the notes contain the complete answer. Otherwise write \
one short search query for the missing fact, using words from the notes.

Question: {question}
Notes:
{notes}
Next search:"""
# endregion


# region: multi_hop
def multi_hop(question: str, index: Index, llm: LLM, k: int = K, k_first: int = 3) -> Retrieval:
    """Search, let the model read the results and ask for what is missing, search again."""
    first = index.search(question, k)
    notes = "\n".join(f"- {index.chunks[i].text}" for i, _ in first[:k_first])
    reply = llm.complete(FOLLOW_UP_PROMPT.format(question=question, notes=notes), max_tokens=30)
    follow_up = (reply.strip().splitlines() or ["DONE"])[0].removeprefix("Next search:").strip(' "')
    if follow_up.upper().startswith("DONE"):
        return Retrieval(first, [question], [{"query": question, "results": first}])

    # Keep the budget of k chunks: the best of the first search, then new ones from the second.
    seen = {i for i, _ in first[:k_first]}
    second = [(i, s) for i, s in index.search(follow_up, k) if i not in seen][: k - k_first]
    steps = [
        {"query": question, "results": first[:k_first]},
        {"query": follow_up, "results": second},
    ]
    return Retrieval(first[:k_first] + second, [question, follow_up], steps)


# endregion


# --------------------------------------------------------------------------- comparison


@dataclass
class Experiment:
    """Everything the comparison needs, built once: chunks, both indexes, the model."""

    documents: list[Document]
    chunks: list[Chunk]
    contexts: list[str]  # the context sentence written for each chunk
    plain: Index
    contextual: Index
    llm: LLM

    def run(self, pattern: str, question: str) -> Retrieval:
        if pattern == "baseline":
            return baseline(question, self.plain)
        if pattern == "hyde":
            return hyde(question, self.plain, self.llm)
        if pattern == "contextual":
            return baseline(question, self.contextual)
        if pattern == "multi_hop":
            return multi_hop(question, self.plain, self.llm)
        raise ValueError(f"Unknown pattern {pattern!r}. Choose one of {PATTERNS}.")


def build_experiment(embed: Embedder, llm: LLM) -> Experiment:
    documents = load_documents()
    chunks = build_chunks(documents)
    pages = {d.id: d for d in documents}
    contexts = [write_context(c, pages[c.doc], llm) for c in chunks]
    plain = Index(chunks, [c.text for c in chunks], embed)
    contextual = Index(chunks, [f"{ctx} {c.text}" for ctx, c in zip(contexts, chunks)], embed)
    return Experiment(documents, chunks, contexts, plain, contextual, llm)


def answered(question: Question, retrieval: Retrieval, chunks: list[Chunk]) -> bool:
    """True when the retrieved chunks hold the evidence for every hop of the question."""
    found = hops_found(question, [chunks[i] for i, _ in retrieval.results])
    return bool(found) and all(found)


def compare(experiment: Experiment, questions: list[Question]) -> dict[str, dict[str, float]]:
    """For each pattern and kind of question: the share of questions with all evidence in the top 5."""
    table: dict[str, dict[str, float]] = {}
    for pattern in PATTERNS:
        hits: dict[str, list[bool]] = {}
        for q in questions:
            if not q.hops:
                continue  # unanswerable questions have nothing to find
            retrieval = experiment.run(pattern, q.question)
            hit = answered(q, retrieval, experiment.chunks)
            hits.setdefault(q.kind, []).append(hit)
            hits.setdefault("all", []).append(hit)
        table[pattern] = {kind: sum(v) / len(v) for kind, v in hits.items()}
    return table


def main() -> None:
    from lessons.m07_rag.l05_advanced_rag.embedder import embed
    from lessons.m07_rag.l05_advanced_rag.recorded import RecordedLLM

    experiment = build_experiment(embed, RecordedLLM())
    questions = load_questions()
    table = compare(experiment, questions)
    kinds = ["keyword", "paraphrase", "plain", "multihop", "all"]
    counts = {kind: sum(q.kind == kind for q in questions if q.hops) for kind in kinds[:-1]}
    counts["all"] = sum(counts.values())
    print(f"{len(experiment.chunks)} chunks, {counts['all']} answerable questions")
    print("questions with all their evidence in the top 5 chunks:\n")
    print(
        f"{'pattern':<12}"
        + "".join(f"{kind + ' (' + str(counts[kind]) + ')':>16}" for kind in kinds)
    )
    for pattern in PATTERNS:
        print(f"{pattern:<12}" + "".join(f"{table[pattern][kind]:>16.0%}" for kind in kinds))


if __name__ == "__main__":
    main()
