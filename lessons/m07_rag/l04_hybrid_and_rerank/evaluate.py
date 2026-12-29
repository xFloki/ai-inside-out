"""Score every retrieval method on the 46 answerable handbook questions.

Each question has exactly one gold chunk: the paragraph that contains its evidence quote.
With one relevant item per query the metrics are simple functions of its rank:

    recall@k   1 if the gold chunk is in the top k, else 0
    MRR@10     1 / rank if rank <= 10, else 0
    nDCG@10    1 / log2(1 + rank) if rank <= 10, else 0

and the table reports their mean over the questions.

    uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.evaluate
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from lessons.common.seeds import seed_everything
from lessons.m07_rag.l04_hybrid_and_rerank.bm25 import BM25, tokenize
from lessons.m07_rag.l04_hybrid_and_rerank.corpus import (
    Chunk,
    Question,
    gold_chunk,
    load_chunks,
    load_questions,
)
from lessons.m07_rag.l04_hybrid_and_rerank.fusion import ranking, reciprocal_rank_fusion
from lessons.m07_rag.l04_hybrid_and_rerank.hybrid import (
    DEPTH,
    POOL,
    Embedder,
    HybridSearch,
    SearchResult,
)
from lessons.m07_rag.l04_hybrid_and_rerank.late_interaction import maxsim_scores
from lessons.m07_rag.l04_hybrid_and_rerank.rerank import PairScorer, rerank

METHODS = ("bm25", "dense", "weighted", "rrf", "rerank", "late")
METHOD_LABELS = {
    "bm25": "BM25",
    "dense": "Dense (MiniLM)",
    "weighted": "Hybrid, weighted scores",
    "rrf": "Hybrid, RRF",
    "rerank": "Hybrid, RRF + cross-encoder",
    "late": "Late interaction (ColBERT)",
}
KINDS = ("keyword", "paraphrase", "plain")
METRICS = ("recall@1", "recall@3", "recall@5", "recall@10", "mrr@10", "ndcg@10")


# region: metrics
def rank_of(gold: int, ranked: Sequence[int]) -> int | None:
    """Position of the gold chunk, counting from 1. None if it was not retrieved."""
    return ranked.index(gold) + 1 if gold in ranked else None


def recall_at_k(rank: int | None, k: int) -> float:
    return 1.0 if rank is not None and rank <= k else 0.0


def reciprocal_rank(rank: int | None, k: int = 10) -> float:
    return 1.0 / rank if rank is not None and rank <= k else 0.0


def ndcg_at_k(rank: int | None, k: int = 10) -> float:
    """With one relevant chunk the ideal DCG is 1, so nDCG is the discount at its rank."""
    return 1.0 / math.log2(1 + rank) if rank is not None and rank <= k else 0.0


def summarize(ranks: Sequence[int | None]) -> dict[str, float]:
    """Mean of every metric over a list of gold ranks."""
    n = len(ranks)
    summary = {f"recall@{k}": sum(recall_at_k(r, k) for r in ranks) / n for k in (1, 3, 5, 10)}
    summary["mrr@10"] = sum(reciprocal_rank(r) for r in ranks) / n
    summary["ndcg@10"] = sum(ndcg_at_k(r) for r in ranks) / n
    return summary


# endregion


class TokenEncoder:
    """Interface of a late-interaction encoder: one array of token vectors per text."""

    def encode(self, texts: Sequence[str], *, is_query: bool) -> list:  # pragma: no cover
        raise NotImplementedError


def run_all(
    chunks: Sequence[Chunk],
    questions: Sequence[Question],
    embed: Embedder,
    score_pairs: PairScorer,
    token_encoder: TokenEncoder,
) -> list[dict]:
    """Run every method on every question. One dict per question with all rankings and scores."""
    texts = [p.search_text for p in chunks]
    engine = HybridSearch(texts, embed, score_pairs)
    chunk_tokens = token_encoder.encode(texts, is_query=False)
    query_tokens = token_encoder.encode([q.question for q in questions], is_query=True)

    runs = []
    for question, tokens in zip(questions, query_tokens):
        result: SearchResult = engine.search(question.question)
        late_scores = maxsim_scores(tokens, chunk_tokens)  # (n_chunks,)
        rankings = {m: getattr(result, m) for m in METHODS if m != "late"}
        rankings["late"] = ranking(late_scores)
        scores = dict(result.scores)
        scores["late"] = {i: float(late_scores[i]) for i in rankings["late"]}
        gold = gold_chunk(question, list(chunks)) if question.evidence else None
        runs.append(
            {
                "question": question,
                "gold": gold,
                "rankings": rankings,
                "scores": scores,
                "gold_rank": {
                    m: rank_of(gold, rankings[m]) if gold is not None else None for m in METHODS
                },
            }
        )
    return runs


def depth_sweep(
    chunks: Sequence[Chunk],
    questions: Sequence[Question],
    embed: Embedder,
    depths: Sequence[int] = (5, 10, 20, 50, 114),
) -> list[dict]:
    """RRF quality as each retriever hands over more results. No reranking, so it is cheap."""
    texts = [p.search_text for p in chunks]
    index, vectors = BM25(texts), embed(texts)
    answerable = [q for q in questions if q.evidence is not None]
    golds = [gold_chunk(q, list(chunks)) for q in answerable]
    lexical = [ranking(index.scores(q.question), positive_only=True) for q in answerable]
    dense = [ranking(vectors @ embed([q.question])[0]) for q in answerable]
    rows = []
    for depth in depths:
        fused = [
            list(reciprocal_rank_fusion([a[:depth], b[:depth]])) for a, b in zip(lexical, dense)
        ]
        ranks = [rank_of(gold, one) for gold, one in zip(golds, fused)]
        in_pool = sum(1 for r in ranks if r is not None and r <= POOL)
        rows.append({"depth": depth, "gold_in_rerank_pool": in_pool, **summarize(ranks)})
    return rows


def rerank_pools(
    chunks: Sequence[Chunk],
    questions: Sequence[Question],
    embed: Embedder,
    score_pairs: PairScorer,
) -> dict[str, dict]:
    """The same cross-encoder over two pools: the fused top 20, and dense retrieval's own top 10.

    A control. If the second does as well, the gain comes from the reranker, not from the fusion.
    """
    texts = [c.search_text for c in chunks]
    engine = HybridSearch(texts, embed, score_pairs)
    ranks: dict[str, list[int | None]] = {"fused, top 20": [], "dense, top 10": []}
    for question in (q for q in questions if q.evidence is not None):
        gold = gold_chunk(question, list(chunks))
        result = engine.search(question.question)
        alone, _ = rerank(question.question, result.dense, texts, score_pairs, pool=10)
        ranks["fused, top 20"].append(rank_of(gold, result.rerank))
        ranks["dense, top 10"].append(rank_of(gold, alone))
    return {
        name: {"gold_first": sum(1 for r in some if r == 1), **summarize(some)}
        for name, some in ranks.items()
    }


# region: stemming
def tokenize_and_strip_plurals(text: str) -> list[str]:
    """The plain tokenizer plus the crudest stemmer there is: drop a final "s".

    "starts" becomes "start" and "codes" becomes "code"; "ss" endings and short words are kept.
    """
    return [
        t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") else t
        for t in tokenize(text)
    ]


def tokenizer_experiment(chunks: Sequence[Chunk], questions: Sequence[Question]) -> dict:
    """BM25 alone on the answerable questions, with and without plural stripping."""
    texts = [c.search_text for c in chunks]
    answerable = [q for q in questions if q.evidence is not None]
    golds = [gold_chunk(q, list(chunks)) for q in answerable]
    results = {}
    for name, tokenizer in (("plain", tokenize), ("strip_plurals", tokenize_and_strip_plurals)):
        index = BM25(texts, tokenizer=tokenizer)
        ranks = [
            rank_of(gold, ranking(index.scores(q.question), positive_only=True)[:DEPTH])
            for q, gold in zip(answerable, golds)
        ]
        results[name] = {"gold_first": sum(1 for r in ranks if r == 1), **summarize(ranks)}
    return results


# endregion


def metrics_table(runs: Sequence[dict]) -> dict[str, dict[str, dict[str, float]]]:
    """``table[method][kind][metric]``, where kind is one of KINDS or "all"."""
    answerable = [run for run in runs if run["gold"] is not None]
    table: dict[str, dict[str, dict[str, float]]] = {}
    for method in METHODS:
        table[method] = {}
        for kind in ("all", *KINDS):
            subset = [r for r in answerable if kind in ("all", r["question"].kind)]
            table[method][kind] = summarize([r["gold_rank"][method] for r in subset])
    return table


def format_table(table: dict[str, dict[str, dict[str, float]]], kind: str = "all") -> str:
    lines = [f"{'method':<30}" + "".join(f"{m:>11}" for m in METRICS)]
    for method in METHODS:
        row = table[method][kind]
        lines.append(f"{METHOD_LABELS[method]:<30}" + "".join(f"{row[m]:>11.3f}" for m in METRICS))
    return "\n".join(lines)


def main() -> None:
    from lessons.m07_rag.l04_hybrid_and_rerank.embedder import embed
    from lessons.m07_rag.l04_hybrid_and_rerank.late_interaction import ColBERTEncoder
    from lessons.m07_rag.l04_hybrid_and_rerank.rerank import cross_encoder_scores

    seed_everything(0)
    chunks = load_chunks()
    questions = load_questions(answerable_only=True)
    runs = run_all(chunks, questions, embed, cross_encoder_scores, ColBERTEncoder())
    table = metrics_table(runs)
    print(f"{len(chunks)} chunks, {len(questions)} questions with one gold chunk each\n")
    for kind in ("all", *KINDS):
        count = sum(1 for q in questions if kind in ("all", q.kind))
        print(f"--- {kind} ({count} questions)")
        print(format_table(table, kind), end="\n\n")
    print("--- RRF alone, by how many results each retriever hands over (all questions)")
    for row in depth_sweep(chunks, questions, embed):
        print(
            f"depth {row['depth']:>3}: recall@10 {row['recall@10']:.3f}  mrr@10 {row['mrr@10']:.3f}"
            f"  gold in the top {POOL}: {row['gold_in_rerank_pool']} of {len(questions)}"
        )
    print(
        "\n--- Is it the fusion or the reranker? The cross-encoder over two pools (all questions)"
    )
    for name, row in rerank_pools(chunks, questions, embed, cross_encoder_scores).items():
        print(
            f"{name:<14} gold first for {row['gold_first']} of {len(questions)}"
            f"  recall@10 {row['recall@10']:.3f}  mrr@10 {row['mrr@10']:.3f}"
        )
    print("\n--- BM25 alone: the tokenizer matters (all questions)")
    for name, row in tokenizer_experiment(chunks, questions).items():
        print(
            f"{name:<14} gold first for {row['gold_first']} of {len(questions)}"
            f"  recall@10 {row['recall@10']:.3f}  mrr@10 {row['mrr@10']:.3f}"
        )


if __name__ == "__main__":
    main()
