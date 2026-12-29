"""Tests for sentence embeddings: the arithmetic by hand, then the exported real vectors."""

from __future__ import annotations

import numpy as np

from lessons.common.export import read_json, read_tensors
from lessons.m03_text_to_numbers.l03_sentence_embeddings.embed import (
    content_words,
    keyword_scores,
    load_corpus,
    mean_pool,
    normalize,
    search,
)
from lessons.m03_text_to_numbers.l03_sentence_embeddings.export import LESSON, QUERIES


def test_mean_pool_averages_real_tokens_and_skips_padding():
    token_vectors = np.array(
        [
            [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]],  # three real tokens
            [[2.0, 0.0], [4.0, 2.0], [100.0, 100.0]],  # two real tokens, one padding
        ]
    )  # (batch=2, time=3, d=2)
    mask = np.array([[1, 1, 1], [1, 1, 0]])
    pooled = mean_pool(token_vectors, mask)
    assert pooled.shape == (2, 2)
    assert np.allclose(pooled, [[3.0, 4.0], [3.0, 1.0]])


def test_normalize_gives_length_one_and_keeps_direction():
    unit = normalize(np.array([[3.0, 4.0], [0.0, 2.0]]))
    assert np.allclose(unit, [[0.6, 0.8], [0.0, 1.0]])


def test_cosine_of_unit_vectors_is_a_dot_product():
    a, b = normalize(np.array([[1.0, 0.0], [1.0, 1.0]]))
    assert np.isclose(a @ b, np.cos(np.pi / 4))  # 45 degrees apart


def test_search_returns_the_best_rows_first():
    corpus = normalize(np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0], [-1.0, 0.0]]))
    query = normalize(np.array([[2.0, 1.0]]))[0]
    top, scores = search(query, corpus, k=3)
    assert top.tolist() == [2, 0, 1]
    assert np.allclose(scores, [3 / np.sqrt(10), 2 / np.sqrt(5), 1 / np.sqrt(5)])


def test_keyword_search_needs_shared_words():
    assert content_words("How do I reset my password?") == {"reset", "password"}
    corpus = ["Reset your password by email.", "Refunds take five days."]
    assert np.allclose(
        keyword_scores("password reset", corpus), [2 / 3, 0.0]
    )  # {reset, password} of {reset, password, email}
    assert keyword_scores("How do I get my money back?", corpus).max() == 0.0


def test_corpus_file_has_twelve_topics_of_twelve_sentences():
    sentences, topics = load_corpus()
    assert len(sentences) == len(set(sentences)) == 144
    assert {topics.count(topic) for topic in set(topics)} == {12}


# --- exported data: real vectors from all-MiniLM-L6-v2 ---------------------------------


def exported():
    corpus = read_json(LESSON, "corpus")
    vectors = read_tensors(LESSON, "corpus_vectors")["vectors"]
    query_vectors = read_tensors(LESSON, "query_vectors")["vectors"]
    queries = read_json(LESSON, "queries")["queries"]
    return corpus, vectors, queries, query_vectors


def test_exported_vectors_are_unit_length_and_match_the_library():
    corpus, vectors, _queries, query_vectors = exported()
    sentences, _ = load_corpus()
    assert [s["text"] for s in corpus["sentences"]] == sentences
    assert vectors.shape == (144, 384)
    assert query_vectors.shape == (len(QUERIES), 384)
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5)
    assert corpus["max_difference_from_library"] < 1e-5  # measured at export time


def test_exported_rankings_can_be_recomputed_from_the_vectors():
    _corpus, vectors, queries, query_vectors = exported()
    for query, vector in zip(queries, query_vectors):
        top, scores = search(vector, vectors, k=5)
        assert [hit["index"] for hit in query["semantic"]] == top.tolist()
        assert np.allclose([hit["score"] for hit in query["semantic"]], scores, atol=1e-3)


def test_semantic_search_finds_answers_that_share_no_words():
    corpus, _, queries, _ = exported()
    sentences = [s["text"] for s in corpus["sentences"]]
    by_text = {query["text"]: query for query in queries}

    refund = by_text["How do I get my money back?"]
    assert sentences[refund["semantic"][0]["index"]].startswith("Refunds are issued")
    assert all("Refund" not in sentences[hit["index"]] for hit in refund["keyword"])

    cats = by_text["feline nap time"]
    assert sentences[cats["semantic"][0]["index"]].startswith("Cats sleep")

    typos = by_text["wehn did peopel land on teh moon"]
    assert "1969" in sentences[typos["semantic"][0]["index"]]


def test_exported_failure_cases_are_real():
    corpus, _, queries, _ = exported()
    sentences = [s["text"] for s in corpus["sentences"]]
    by_text = {query["text"]: query for query in queries}
    # Negation is mostly ignored: asking for a planet that is NOT hot returns the hottest.
    negation = by_text["Which planet is not hot?"]
    assert "hottest" in sentences[negation["semantic"][0]["index"]]
    # An English-only model has nothing to say about a Spanish query.
    spanish = by_text["¿Cuántas horas duerme un gato?"]
    assert spanish["semantic"][0]["score"] < 0.2


def test_exported_similarity_matrix():
    data = read_json(LESSON, "similarity")
    matrix = np.array(data["matrix"])
    names = data["sentences"]
    assert np.allclose(matrix, matrix.T, atol=1e-3)
    assert np.allclose(np.diag(matrix), 1.0, atol=1e-3)
    cat, kitten = names.index("The cat sleeps on the sofa."), names.index("A kitten is napping on the couch.")  # fmt: skip
    stocks = names.index("Stock prices fell sharply today.")
    assert matrix[cat, kitten] > 0.7 > 0.1 > matrix[cat, stocks]
    # Word order barely registers: who bit whom changes the vector very little.
    assert matrix[names.index("The dog bit the man."), names.index("The man bit the dog.")] > 0.95


def test_exported_pipeline_adds_up():
    data = read_json(LESSON, "pipeline")
    first, second = data["sentences"]
    assert first["tokens"][0] == "[CLS]"
    assert first["tokens"][-1] == "[SEP]"
    assert second["mask"] == [1, 1, 1, 1, 1, 0, 0, 0, 0]  # padded to the longer sentence
    real = np.array(first["token_vectors"])[np.array(first["mask"]) == 1]
    assert np.allclose(real.mean(axis=0), first["pooled"], atol=1e-3)
    assert np.allclose(np.array(first["pooled"]) / first["norm"], first["unit"], atol=1e-3)
    assert 0.8 < data["cosine_if_padding_averaged"] < 0.9
    assert data["parameters"] == 22_713_216
