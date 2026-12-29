"""Tests for m07_rag/l05_hybrid_and_rerank. Fast and offline: no model is ever loaded."""

from __future__ import annotations

import json
import math
import re
import zlib

import numpy as np
import pytest

from lessons.common.data import repo_root
from lessons.common.export import read_json, to_jsonable
from lessons.m07_rag.l05_hybrid_and_rerank import export
from lessons.m07_rag.l05_hybrid_and_rerank.bm25 import BM25, tokenize
from lessons.m07_rag.l05_hybrid_and_rerank.corpus import (
    gold_chunk,
    load_chunks,
    load_questions,
    split_chunks,
)
from lessons.m07_rag.l05_hybrid_and_rerank.embedder import toy_embed
from lessons.m07_rag.l05_hybrid_and_rerank.evaluate import (
    METHODS,
    METRICS,
    ndcg_at_k,
    rank_of,
    recall_at_k,
    reciprocal_rank,
    summarize,
)
from lessons.m07_rag.l05_hybrid_and_rerank.fusion import (
    ranking,
    reciprocal_rank_fusion,
    weighted_score_fusion,
)
from lessons.m07_rag.l05_hybrid_and_rerank.hybrid import HybridSearch
from lessons.m07_rag.l05_hybrid_and_rerank.late_interaction import maxsim, maxsim_scores
from lessons.m07_rag.l05_hybrid_and_rerank.rerank import rerank

DOCS = [
    "the generator failed to start",
    "start the engines and check the fuel",
    "the cook starts dinner at seven",
]
COMMITTED = repo_root() / "web" / "public" / "data" / export.LESSON


# ------------------------------------------------------------------ toy models


def toy_pair_scores(query: str, chunks) -> np.ndarray:
    """Stand-in for the cross-encoder: how many distinct query words the chunk contains."""
    words = set(tokenize(query))
    return np.array([float(len(words & set(tokenize(p)))) for p in chunks], dtype=np.float32)


class ToyTokenEncoder:
    """Stand-in for ColBERT: one fixed pseudo-random unit vector per word."""

    def encode(self, texts, *, is_query: bool) -> list[np.ndarray]:
        out = []
        for text in texts:
            words = re.findall(r"[a-z0-9]+", text.lower()) or ["empty"]
            rows = [np.random.default_rng(zlib.crc32(w.encode())).normal(size=8) for w in words]
            rows = np.array(rows, dtype=np.float32)
            out.append(rows / np.linalg.norm(rows, axis=1, keepdims=True))
        return out


# ------------------------------------------------------------------------ BM25


def test_tokenize_is_lowercase_alphanumeric_runs():
    assert tokenize("Fault code E-417: the Generator!") == [
        "fault",
        "code",
        "e",
        "417",
        "the",
        "generator",
    ]


def test_bm25_matches_a_hand_computed_score():
    index = BM25(DOCS)  # N = 3, lengths 5, 7, 6, so avgdl = 6
    assert index.avgdl == 6.0
    idf_generator = math.log(1 + (3 - 1 + 0.5) / (1 + 0.5))  # in 1 document
    idf_start = math.log(1 + (3 - 2 + 0.5) / (2 + 0.5))  # in 2 documents ("starts" is another word)
    norm = 1.2 * (1 - 0.75 + 0.75 * 5 / 6)  # document 0 has 5 tokens
    expected = idf_generator * 1 * 2.2 / (1 + norm) + idf_start * 1 * 2.2 / (1 + norm)
    assert index.scores("generator start")[0] == pytest.approx(expected)
    assert expected == pytest.approx(1.5570, abs=1e-4)
    assert index.scores("generator start")[2] == 0.0  # shares no token with the query


def test_bm25_rarer_terms_weigh_more_and_unknown_terms_weigh_nothing():
    index = BM25(DOCS)
    assert index.idf("generator") > index.idf("start") > index.idf("the") > 0
    assert index.idf("submarine") == 0.0
    assert index.scores("submarine").tolist() == [0.0, 0.0, 0.0]


def test_bm25_term_frequency_saturates():
    index = BM25(["seal", "seal seal", "seal seal seal seal", "kelp", "kelp"], b=0.0)
    one, two, four = index.scores("seal")[:3]
    assert one < two < four
    assert (two - one) > (four - two)  # two more repeats add less than the first repeat did
    assert four < index.idf("seal") * (index.k1 + 1)  # the ceiling no repetition can pass


def test_bm25_length_normalization():
    texts = ["seal", "seal kelp kelp kelp kelp kelp"]
    assert BM25(texts).scores("seal")[0] > BM25(texts).scores("seal")[1]
    flat = BM25(texts, b=0.0).scores("seal")
    assert flat[0] == pytest.approx(flat[1])  # b = 0 switches the length penalty off


def test_bm25_term_scores_add_up_and_ignore_repeated_query_terms():
    index = BM25(DOCS)
    parts = index.term_scores("start start generator", 0)
    assert list(parts) == ["start", "generator"]
    assert sum(parts.values()) == pytest.approx(index.scores("generator start")[0])


# ---------------------------------------------------------------------- fusion


def test_ranking_is_stable_and_can_drop_zeros():
    assert ranking(np.array([0.5, 2.0, 0.5, 0.0])) == [1, 0, 2, 3]
    assert ranking(np.array([0.5, 2.0, 0.5, 0.0]), positive_only=True) == [1, 0, 2]


def test_rrf_on_a_hand_worked_example():
    fused = reciprocal_rank_fusion([[0, 1, 2], [2, 0, 3]], k=60)
    assert fused[0] == pytest.approx(1 / 61 + 1 / 62)
    assert fused[2] == pytest.approx(1 / 63 + 1 / 61)
    assert fused[1] == pytest.approx(1 / 62)
    assert fused[3] == pytest.approx(1 / 63)
    assert list(fused) == [0, 2, 1, 3]


def test_rrf_rewards_agreement_over_one_first_place():
    # Document 9 is first in one list only; document 5 is second in both.
    fused = reciprocal_rank_fusion([[9, 5, 1], [7, 5, 2]])
    assert next(iter(fused)) == 5


def test_weighted_score_fusion_on_a_hand_worked_example():
    lexical = {0: 10.0, 1: 5.0, 2: 0.0}  # normalized: 1, 0.5, 0
    dense = {1: 0.9, 2: 0.7, 3: 0.5}  # normalized: 1, 0.5, 0
    fused = weighted_score_fusion([lexical, dense], weights=[0.5, 0.5])
    assert fused == pytest.approx({1: 0.75, 0: 0.5, 2: 0.25, 3: 0.0})
    assert list(fused) == [1, 0, 2, 3]


# ---------------------------------------------------- rerank and late interaction


def test_rerank_reorders_the_pool_and_keeps_the_tail():
    texts = ["red boat", "blue boat engine", "green engine fuel boat", "kelp", "seal"]
    order, scores = rerank("boat engine fuel", [3, 0, 1, 2, 4], texts, toy_pair_scores, pool=4)
    assert order == [2, 1, 0, 3, 4]
    assert scores == {2: 3.0, 1: 2.0, 0: 1.0, 3: 0.0}


def test_maxsim_on_tiny_arrays():
    query = np.array([[1.0, 0.0], [0.0, 1.0]])
    chunk = np.array([[1.0, 0.0], [0.6, 0.8]])
    # query token 0 matches chunk token 0 exactly (1.0); query token 1 is closest to (0.6, 0.8)
    assert maxsim(query, chunk) == pytest.approx(1.0 + 0.8)
    other = np.array([[-1.0, 0.0]])
    assert maxsim_scores(query, [chunk, other]).tolist() == pytest.approx([1.8, -1.0])


def test_maxsim_does_not_shrink_when_a_chunk_gets_longer():
    rng = np.random.default_rng(0)
    query, chunk, extra = (
        rng.normal(size=(3, 4)),
        rng.normal(size=(5, 4)),
        rng.normal(size=(2, 4)),
    )
    assert maxsim(query, np.vstack([chunk, extra])) >= maxsim(query, chunk)


# --------------------------------------------------------------------- metrics


def test_metrics_on_hand_worked_ranks():
    assert rank_of(7, [3, 7, 9]) == 2
    assert rank_of(8, [3, 7, 9]) is None
    assert recall_at_k(3, 3) == 1.0
    assert recall_at_k(4, 3) == 0.0
    assert recall_at_k(None, 10) == 0.0
    assert reciprocal_rank(4) == 0.25
    assert reciprocal_rank(11) == 0.0
    assert ndcg_at_k(1) == 1.0
    assert ndcg_at_k(3) == pytest.approx(0.5)  # 1 / log2(4)

    summary = summarize([1, 2, None, 11])
    assert summary["recall@1"] == 0.25
    assert summary["recall@3"] == 0.5
    assert summary["recall@10"] == 0.5
    assert summary["mrr@10"] == pytest.approx((1 + 0.5) / 4)
    assert summary["ndcg@10"] == pytest.approx((1 + 1 / math.log2(3)) / 4)


# ------------------------------------------------------------ corpus and pipeline


def test_split_chunks_attaches_headings():
    chunks = split_chunks("x", "# Title\n\nIntro.\n\n## Part\n\nOne.\n\nTwo.\n")
    assert [(p.id, p.heading, p.text) for p in chunks] == [
        ("x#0", "", "Intro."),
        ("x#1", "Part", "One."),
        ("x#2", "Part", "Two."),
    ]
    assert chunks[1].search_text == "Title. Part. One."


def test_every_answerable_question_has_exactly_one_gold_chunk():
    chunks = load_chunks()
    questions = load_questions(answerable_only=True)
    assert len(chunks) == 114
    assert len(questions) == 46
    for question in questions:
        gold_chunk(question, chunks)  # raises unless exactly one paragraph holds the quote


def test_hybrid_search_with_toy_models():
    texts = ["the generator failed to start", "boats return before sunset", "dinner is at seven"]
    engine = HybridSearch(texts, toy_embed, toy_pair_scores)
    result = engine.search("when is dinner")
    assert result.bm25 == [2]  # only one chunk shares a word with the query
    assert sorted(result.dense) == [0, 1, 2]
    assert result.rrf[0] == 2
    assert result.rerank[0] == 2
    assert set(result.scores) == {"bm25", "dense", "weighted", "rrf", "rerank"}


# ---------------------------------------------------------------------- export


@pytest.fixture(scope="module")
def toy_payloads():
    return export.build(toy_embed, toy_pair_scores, ToyTokenEncoder())


def test_export_is_reproducible(tmp_data_dir, toy_payloads):
    export.write(toy_payloads)
    names = ("chunks", "rankings", "metrics", "bm25_index")
    first = {n: (tmp_data_dir / export.LESSON / f"{n}.json").read_bytes() for n in names}
    export.write(export.build(toy_embed, toy_pair_scores, ToyTokenEncoder()))
    for name in names:
        assert (tmp_data_dir / export.LESSON / f"{name}.json").read_bytes() == first[name]
    assert len(read_json(export.LESSON, "chunks")["chunks"]) == 114


def check_shape(payloads: dict) -> None:
    chunks = payloads["chunks"]["chunks"]
    assert set(chunks[0]) == {"id", "doc", "title", "heading", "text"}

    rankings = payloads["rankings"]
    assert [m["id"] for m in rankings["methods"]] == list(METHODS)
    assert len(rankings["questions"]) == 48
    for q in rankings["questions"]:
        assert set(q["top"]) == set(METHODS)
        for method in METHODS:
            assert len(q["top"][method]) <= rankings["top"]
            assert all(0 <= doc < len(chunks) for doc, _ in q["top"][method])
        assert len(q["bm25_contributions"]) == len(q["top"]["bm25"])
        assert all(len(row) == len(q["bm25_terms"]) for row in q["bm25_contributions"])
        assert len(q["rrf_ranks"]) == len(q["top"]["rrf"])
        if q["kind"] == "unanswerable":
            assert q["gold"] is None
        else:
            assert q["gold_rank"]["late"] is not None  # late interaction ranks every chunk

    metrics = payloads["metrics"]
    assert metrics["n_questions"] == {"all": 46, "keyword": 12, "paraphrase": 22, "plain": 12}
    for method in METHODS:
        for kind in metrics["kinds"]:
            row = metrics["table"][method][kind]
            assert set(row) == set(METRICS)
            assert all(0.0 <= value <= 1.0 for value in row.values())
            assert row["recall@1"] <= row["recall@3"] <= row["recall@5"] <= row["recall@10"]


def test_toy_export_has_the_documented_shape(toy_payloads):
    check_shape(json.loads(json.dumps(to_jsonable(toy_payloads))))


def test_committed_export_has_the_documented_shape():
    names = ("chunks", "rankings", "metrics", "bm25_index")
    payloads = {n: json.loads((COMMITTED / f"{n}.json").read_text())["data"] for n in names}
    check_shape(payloads)


def test_committed_bm25_scores_can_be_recomputed_from_the_exported_index():
    """What the browser does: score a query using only bm25_index.json."""
    index = json.loads((COMMITTED / "bm25_index.json").read_text())["data"]
    rankings = json.loads((COMMITTED / "rankings.json").read_text())["data"]
    k1, b, avgdl = index["k1"], index["b"], index["avgdl"]

    def score(query: str) -> dict[int, float]:
        totals: dict[int, float] = {}
        for term in dict.fromkeys(re.findall(r"[a-z0-9]+", query.lower())):
            for doc, tf in index["postings"].get(term, []):
                norm = k1 * (1 - b + b * index["doc_len"][doc] / avgdl)
                totals[doc] = totals.get(doc, 0.0) + index["idf"][term] * tf * (k1 + 1) / (
                    tf + norm
                )
        return totals

    for q in rankings["questions"]:
        totals = score(q["question"])
        for (doc, exported), contributions in zip(q["top"]["bm25"], q["bm25_contributions"]):
            assert totals[doc] == pytest.approx(exported, rel=1e-3)
            assert sum(contributions) == pytest.approx(exported, rel=1e-3)
        best = sorted(totals, key=lambda d: (-totals[d], d))[: len(q["top"]["bm25"])]
        assert best[0] == q["top"]["bm25"][0][0]


def test_stripping_plurals_makes_start_match_starts():
    from lessons.m07_rag.l05_hybrid_and_rerank.evaluate import (
        tokenize_and_strip_plurals,
        tokenizer_experiment,
    )

    assert tokenize_and_strip_plurals("The cook starts dinner; glass codes") == [
        "the",
        "cook",
        "start",
        "dinner",
        "glass",
        "code",
    ]
    plain = BM25(["the cook starts dinner"])
    stemmed = BM25(["the cook starts dinner"], tokenizer=tokenize_and_strip_plurals)
    assert plain.scores("start")[0] == 0.0
    assert stemmed.scores("start")[0] > 0.0

    result = tokenizer_experiment(load_chunks(), load_questions())
    assert set(result) == {"plain", "strip_plurals"}
    assert result["strip_plurals"]["gold_first"] >= result["plain"]["gold_first"]
