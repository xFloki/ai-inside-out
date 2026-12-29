"""Export the data that the "Hybrid search and reranking" page shows.

    uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.export

Writes four files to web/public/data/m07_rag/l04_hybrid_and_rerank/ (schemas in the README):

    chunks.json     the 114 handbook paragraphs that are searched
    rankings.json     for each of the 48 questions, the top 10 of every method, with scores
    metrics.json      recall@k, MRR@10 and nDCG@10 by method and by kind of question
    bm25_index.json   everything the browser needs to run BM25 on a query the learner types

The first run downloads three models (about 300 MB) and takes a few minutes on a CPU; scores
are cached under .cache/, so later runs take seconds. Running it twice gives identical files.
"""

from __future__ import annotations

from dataclasses import asdict

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l04_hybrid_and_rerank.bm25 import BM25, tokenize
from lessons.m07_rag.l04_hybrid_and_rerank.corpus import load_chunks, load_questions
from lessons.m07_rag.l04_hybrid_and_rerank.evaluate import (
    KINDS,
    METHOD_LABELS,
    METHODS,
    METRICS,
    TokenEncoder,
    depth_sweep,
    metrics_table,
    run_all,
    tokenizer_experiment,
)
from lessons.m07_rag.l04_hybrid_and_rerank.hybrid import DEPTH, POOL, Embedder
from lessons.m07_rag.l04_hybrid_and_rerank.rerank import PairScorer

LESSON = "m07_rag/l04_hybrid_and_rerank"
SEED = 0
TOP = 10  # how many results per method the page shows


def build_bm25_index(index: BM25) -> dict:
    """The index in a form the browser can score with: IDF per term and postings lists."""
    terms = sorted(index.df)
    return {
        "tokenizer": "lowercase, then every match of /[a-z0-9]+/g; distinct query terms only",
        "formula": "sum over terms of idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len / avgdl))",
        "k1": index.k1,
        "b": index.b,
        "n_docs": index.n_docs,
        "avgdl": index.avgdl,
        "doc_len": index.doc_len,
        "idf": {term: index.idf(term) for term in terms},
        "postings": {
            term: [[doc, c[term]] for doc, c in enumerate(index.term_counts) if term in c]
            for term in terms
        },
    }


def build_question(run: dict, index: BM25) -> dict:
    """One question: top results of every method, and why BM25 and RRF scored them that way."""
    question, rankings, scores = run["question"], run["rankings"], run["scores"]
    terms = list(dict.fromkeys(tokenize(question.question)))
    bm25_top, rrf_top = rankings["bm25"][:TOP], rankings["rrf"][:TOP]
    position = {
        m: {doc: r for r, doc in enumerate(rankings[m], start=1)} for m in ("bm25", "dense")
    }
    return {
        "id": question.id,
        "kind": question.kind,
        "question": question.question,
        "answer": question.answer,
        "gold": run["gold"],
        "gold_rank": run["gold_rank"],
        "top": {m: [[doc, scores[m][doc]] for doc in rankings[m][:TOP]] for m in METHODS},
        "bm25_terms": [{"term": t, "idf": index.idf(t), "df": index.df.get(t, 0)} for t in terms],
        # one row per BM25 result in "top", one column per entry of "bm25_terms"
        "bm25_contributions": [
            list(index.term_scores(question.question, d).values()) for d in bm25_top
        ],
        # one row per RRF result in "top": its rank in the BM25 list and in the dense list
        "rrf_ranks": [[position["bm25"].get(d), position["dense"].get(d)] for d in rrf_top],
    }


def build(embed: Embedder, score_pairs: PairScorer, token_encoder: TokenEncoder) -> dict[str, dict]:
    """Compute every file's payload. The models are passed in, so tests can use toy ones."""
    seed_everything(SEED)
    chunks = load_chunks()
    questions = load_questions()
    runs = run_all(chunks, questions, embed, score_pairs, token_encoder)
    index = BM25([p.search_text for p in chunks])
    answerable = [q for q in questions if q.evidence is not None]
    texts = [c.search_text for c in chunks]
    token_vectors = token_encoder.encode(texts, is_query=False)  # one (n_tokens, dim) array each
    return {
        "chunks": {"chunks": [asdict(p) for p in chunks]},
        "rankings": {
            "methods": [{"id": m, "label": METHOD_LABELS[m]} for m in METHODS],
            "top": TOP,
            "fusion_depth": DEPTH,
            "rerank_pool": POOL,
            "rrf_k": 60,
            "questions": [build_question(run, index) for run in runs],
        },
        "metrics": {
            "methods": [{"id": m, "label": METHOD_LABELS[m]} for m in METHODS],
            "kinds": ["all", *KINDS],
            "metrics": list(METRICS),
            "n_questions": {
                kind: sum(1 for q in answerable if kind in ("all", q.kind))
                for kind in ("all", *KINDS)
            },
            "n_chunks": len(chunks),
            # what each kind of index stores per chunk: one vector, or one vector per token
            "storage": {
                "dense_dim": int(embed(texts).shape[1]),  # same call as the search, so it is cached
                "late_dim": int(token_vectors[0].shape[1]),
                "late_vectors_per_chunk": sum(len(v) for v in token_vectors) / len(chunks),
            },
            "table": metrics_table(runs),
            # RRF without reranking, as the number of results per retriever changes
            "depth_sweep": depth_sweep(chunks, questions, embed),
            # BM25 alone, with the plain tokenizer and with a final "s" stripped from every token
            "tokenizer_experiment": tokenizer_experiment(chunks, questions),
        },
        "bm25_index": build_bm25_index(index),
    }


def write(payloads: dict[str, dict]) -> None:
    for name, payload in payloads.items():
        path = write_json(LESSON, name, payload, seed=SEED)
        print(f"wrote {path}")


def main() -> None:
    from lessons.m07_rag.l04_hybrid_and_rerank.embedder import embed
    from lessons.m07_rag.l04_hybrid_and_rerank.late_interaction import ColBERTEncoder
    from lessons.m07_rag.l04_hybrid_and_rerank.rerank import cross_encoder_scores

    write(build(embed, cross_encoder_scores, ColBERTEncoder()))


if __name__ == "__main__":
    main()
