"""Why did a pattern find a chunk? Change one thing at a time and look at its rank.

    uv run python -m lessons.m07_rag.l06_advanced_rag.why

A pattern that wins a question does not say why it won. Two checks on the recorded replies:

* **Contextual retrieval** changes every vector of the index at once. A chunk can climb because its
  own context helps it, or because the context of the other chunks moves them away.
* **HyDE** replaces the question with a passage. The parts of the passage can be searched alone.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from lessons.m07_rag.l06_advanced_rag.advanced_rag import Embedder, contextual_texts
from lessons.m07_rag.l06_advanced_rag.corpus import Chunk, hops_found, load_questions

BOATS_QUESTION = "At what wind speed are the boats pulled out of the water?"
BOATS_CLAIM = "The boats are pulled out of the water when the wind speed reaches 25 knots."
BOATS_DETAIL = (
    "This speed is carefully monitored to prevent any accidental drift or loss of control."
)


def rank_of(chunk: int, vectors: np.ndarray, query: np.ndarray) -> int:
    """The place of one chunk when all are sorted by similarity to ``query`` (1 is best)."""
    scores = vectors @ query  # (n_chunks,)
    return int((scores > scores[chunk]).sum()) + 1


def context_ranks(
    chunk: int, question: str, chunks: Sequence[Chunk], contexts: Sequence[str], embed: Embedder
) -> dict[str, int]:
    """Rank of a chunk when nobody, only it, only the others, or everybody gets a context."""
    plain = embed([c.text for c in chunks])  # (n_chunks, dim)
    context = embed(contextual_texts(list(chunks), list(contexts)))  # (n_chunks, dim)
    own, others = plain.copy(), context.copy()
    own[chunk], others[chunk] = context[chunk], plain[chunk]
    query = embed([question])[0]
    indexes = {"nobody": plain, "only it": own, "only the others": others, "everybody": context}
    return {name: rank_of(chunk, vectors, query) for name, vectors in indexes.items()}


def main() -> None:
    from lessons.m07_rag.l06_advanced_rag.advanced_rag import build_experiment
    from lessons.m07_rag.l06_advanced_rag.embedder import embed
    from lessons.m07_rag.l06_advanced_rag.recorded import RecordedLLM

    experiment = build_experiment(embed, RecordedLLM())
    chunks, contexts = experiment.chunks, experiment.contexts

    print("The questions contextual retrieval wins. Rank of the chunk the basic search missed")
    print(
        f"when these chunks have a context:\n\n{'nobody':>8}{'only it':>9}{'others':>8}{'all':>5}"
    )
    for q in load_questions():
        basic, contextual = (experiment.run(p, q.question) for p in ("baseline", "contextual"))
        before = hops_found(q, [chunks[i] for i, _ in basic.results])
        after = hops_found(q, [chunks[i] for i, _ in contextual.results])
        if not q.hops or all(before) or not all(after):
            continue
        hop = before.index(False)
        chunk = next(c.id for c in chunks if hops_found(q, [c])[hop])
        ranks = list(context_ranks(chunk, q.question, chunks, contexts, embed).values())
        print("{:>8}{:>9}{:>8}{:>5}  {}".format(*ranks, q.question))

    passage = experiment.run("hyde", BOATS_QUESTION).queries[0]
    searches = {
        "the question": BOATS_QUESTION,
        "the made-up claim alone": BOATS_CLAIM,
        "the claim and the invented detail": f"{BOATS_CLAIM} {BOATS_DETAIL}",
        "the whole passage": passage,
        "the whole passage, with the right number": passage.replace("25", "40"),
    }
    gold = next(c.id for c in chunks if "gusts above 40 knots" in c.text)
    vectors = embed(list(searches.values()))
    print("\nRank of the chunk about hauling out the boats, when you search with:\n")
    for name, vector in zip(searches, vectors):
        print(f"{rank_of(gold, experiment.plain.vectors, vector):>8}  {name}")
    print(f"\ncosine similarity of the last two: {vectors[-2] @ vectors[-1]:.3f}")


if __name__ == "__main__":
    main()
