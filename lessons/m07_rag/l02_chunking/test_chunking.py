"""Tests for m07_rag/l02_chunking. Fast and offline: no test loads the embedding model."""

from __future__ import annotations

import itertools
import json
import re

import numpy as np
import pytest
from tokenizers import Tokenizer, models, pre_tokenizers

from lessons.common.data import repo_root
from lessons.common.export import read_json
from lessons.m07_rag.l02_chunking import export
from lessons.m07_rag.l02_chunking.chunkers import (
    CHUNKERS,
    by_sentence,
    by_structure,
    fixed_size,
    n_words,
    pack,
    recursive,
    spans,
)
from lessons.m07_rag.l02_chunking.corpus import load_documents, load_questions
from lessons.m07_rag.l02_chunking.embedder import toy_embed
from lessons.m07_rag.l02_chunking.evaluate import (
    evaluate,
    first_relevant_rank,
    mrr,
    recall_at_k,
    truncation_experiment,
)
from lessons.m07_rag.l02_chunking.with_libraries import by_tokens, visible_chars

DOCUMENTS = load_documents()
QUESTIONS = load_questions()
CONFIGS = [(size, overlap) for size in (8, 20, 60, 150) for overlap in (0, size // 4, size // 2)]
WORDS = "one two three four five six seven eight nine ten"


def test_corpus_is_the_handbook():
    assert len(DOCUMENTS) == 24
    assert len(QUESTIONS) == 46
    assert len(load_questions(answerable_only=False)) == 48
    by_id = {doc.id: doc for doc in DOCUMENTS}
    assert all(by_id[q.doc].text.count(q.evidence) == 1 for q in QUESTIONS)


@pytest.mark.parametrize("strategy", list(CHUNKERS))
def test_offsets_reproduce_the_text_and_sizes_are_respected(strategy):
    for doc in DOCUMENTS[:6]:
        for size, overlap in CONFIGS:
            chunks = CHUNKERS[strategy](doc.text, size, overlap)
            assert chunks
            for chunk in chunks:
                assert doc.text[chunk.start : chunk.end] == chunk.text
                assert chunk.text == chunk.text.strip()
                assert 1 <= n_words(chunk.text) <= size
            starts = [chunk.start for chunk in chunks]
            assert starts == sorted(starts)


@pytest.mark.parametrize("strategy", ["fixed", "sentence", "recursive"])
def test_every_word_is_in_some_chunk(strategy):
    doc = DOCUMENTS[3]
    for size, overlap in CONFIGS:
        covered = np.zeros(len(doc.text), dtype=bool)
        for chunk in CHUNKERS[strategy](doc.text, size, overlap):
            covered[chunk.start : chunk.end] = True
        assert all(covered[a:b].all() for a, b in spans(doc.text, r"\s+"))


def test_fixed_size_by_hand():
    chunks = fixed_size(WORDS, size=4, overlap=1)
    assert [c.text for c in chunks] == [
        "one two three four",
        "four five six seven",
        "seven eight nine ten",
    ]
    assert [c.text for c in fixed_size(WORDS, size=4)] == [
        "one two three four",
        "five six seven eight",
        "nine ten",
    ]
    assert len(fixed_size(WORDS, size=50)) == 1
    with pytest.raises(ValueError, match="overlap"):
        fixed_size(WORDS, size=4, overlap=4)


def test_fixed_size_overlap_is_exact_on_a_real_page():
    text = DOCUMENTS[3].text
    chunks = fixed_size(text, size=40, overlap=10)
    for previous, current in itertools.pairwise(chunks):
        shared = text[current.start : previous.end]
        assert n_words(shared) == 10


def test_sentences_are_never_cut_and_overlap_repeats_whole_sentences():
    text = "Aa bb cc. Dd ee ff gg. Hh ii. Jj kk ll mm nn."
    assert [c.text for c in by_sentence(text, size=7)] == [
        "Aa bb cc. Dd ee ff gg.",
        "Hh ii. Jj kk ll mm nn.",
    ]
    # With room for 4 repeated words, the second chunk starts by repeating "Dd ee ff gg."
    # and the third by repeating "Hh ii.".
    assert [c.text for c in by_sentence(text, size=7, overlap=4)] == [
        "Aa bb cc. Dd ee ff gg.",
        "Dd ee ff gg. Hh ii.",
        "Hh ii. Jj kk ll mm nn.",
    ]
    # A sentence longer than the size is broken into runs of words.
    assert [c.text for c in by_sentence(text, size=3)][-2:] == ["Jj kk ll", "mm nn."]


def test_pack_never_repeats_more_than_the_overlap():
    text = DOCUMENTS[3].text
    sentences = spans(text, r"(?<=[.!?])\s+|\n\s*\n")
    for overlap in (0, 10, 25):
        chunks = pack(text, sentences, size=50, overlap=overlap)
        for previous, current in itertools.pairwise(chunks):
            assert n_words(text[current.start : previous.end]) <= overlap


def test_recursive_prefers_coarse_separators():
    text = "# T\n\nIntro one two.\n\n## A\n\nAlpha beta gamma. Delta epsilon.\n\n## B\n\nZeta eta."
    # Everything fits: one chunk.
    assert len(recursive(text, size=50)) == 1
    # Sections fit, the page does not: cut at headings only.
    assert [c.text.split("\n")[0] for c in recursive(text, size=8)] == ["# T", "## A", "## B"]
    # Section A (7 words with its heading) does not fit in 5: it alone is cut finer.
    assert [c.text for c in recursive(text, size=5)] == [
        "# T\n\nIntro one two.",
        "## A",
        "Alpha beta gamma. Delta epsilon.",
        "## B\n\nZeta eta.",
    ]


def test_structure_chunks_stay_inside_their_section_and_carry_the_heading_path():
    doc = DOCUMENTS[3]  # "Power system"
    for size, overlap in CONFIGS:
        chunks = by_structure(doc.text, size, overlap)
        for chunk in chunks:
            assert "#" not in chunk.text  # no heading line inside: a chunk never crosses one
            assert chunk.context.startswith("Power system")
            assert chunk.embed_text == f"{chunk.context}\n{chunk.text}"
    chunk = next(c for c in by_structure(doc.text, 60) if "E-417" in c.text)
    assert chunk.context == "Power system > Fault codes"
    paths = {c.context for c in by_structure(doc.text, 60)}
    assert paths == {
        "Power system",
        "Power system > Where the power comes from",
        "Power system > Heavy loads",
        "Power system > Fault codes",
    }


def test_metrics_by_hand():
    ranks = [1, 3, None, 2]
    assert recall_at_k(ranks, 1) == 0.25
    assert recall_at_k(ranks, 3) == 0.75
    assert mrr(ranks) == pytest.approx((1 + 1 / 3 + 0 + 1 / 2) / 4)
    scores = np.array([0.1, 0.9, 0.5, 0.7])
    assert first_relevant_rank(scores, np.array([False, False, True, False])) == 3
    assert first_relevant_rank(scores, np.array([True, False, True, False])) == 3
    assert first_relevant_rank(scores, np.array([False, False, False, False])) is None


def test_small_fixed_chunks_cut_evidence_and_overlap_repairs_it():
    plain = evaluate(DOCUMENTS, QUESTIONS, "fixed", 20, 0, toy_embed)
    overlapped = evaluate(DOCUMENTS, QUESTIONS, "fixed", 20, 10, toy_embed)
    whole = evaluate(DOCUMENTS, QUESTIONS, "sentence", 80, 0, toy_embed)
    assert plain["cut"] > overlapped["cut"] > whole["cut"] == 0
    assert overlapped["n_chunks"] > plain["n_chunks"]
    assert overlapped["redundancy"] == pytest.approx(2.0, abs=0.1)
    assert plain["redundancy"] == pytest.approx(1.0)
    assert len(plain["ranks"]) == len(QUESTIONS)
    assert (plain["cut"] == 0) == all(rank is not None for rank in plain["ranks"])


def test_truncation_hides_evidence_from_the_embedder():
    backend = export.toy_backend()
    runs = truncation_experiment(
        DOCUMENTS,
        QUESTIONS,
        lambda texts, limit: backend.embed(texts, max_tokens=limit),
        backend.visible_chars,
        limits=(32, 1000),
    )
    short, full = runs
    assert all(full["seen"])
    assert 0 < sum(short["seen"]) < len(QUESTIONS) / 2
    assert recall_at_k(full["ranks"], 3) > recall_at_k(short["ranks"], 3)
    text = DOCUMENTS[0].text
    assert text[: backend.visible_chars(text, 12)].split() == text.split()[:10]


def test_by_tokens_with_a_tokenizer_built_offline():
    vocab = {word: i for i, word in enumerate(["[UNK]", *WORDS.split()])}
    tokenizer = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
    tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
    chunks = by_tokens(WORDS, tokenizer, size=4, overlap=1)
    assert [c.text for c in chunks] == [c.text for c in fixed_size(WORDS, size=4, overlap=1)]
    assert WORDS[: visible_chars(WORDS, tokenizer, limit=5)] == "one two three"
    assert visible_chars(WORDS, tokenizer, limit=100) == len(WORDS)


def test_export_is_reproducible_and_complete(tmp_data_dir):
    sizes, overlaps = (40, 120), (0.0, 0.25)
    export.main(export.toy_backend(), sizes, overlaps)
    names = ("sweep", "document", "truncation")
    first = {name: (tmp_data_dir / export.LESSON / f"{name}.json").read_bytes() for name in names}
    export.main(export.toy_backend(), sizes, overlaps)
    for name in names:
        assert (tmp_data_dir / export.LESSON / f"{name}.json").read_bytes() == first[name]

    sweep = read_json(export.LESSON, "sweep")
    assert sweep["sizes"] == [40, 120]
    assert np.array(sweep["metrics"]["fixed"]["mrr"]).shape == (2, 2)
    assert np.array(sweep["ranks"]["structure"]).shape == (2, 2, 46)


def committed(name: str) -> dict:
    path = repo_root() / "web" / "public" / "data" / export.LESSON / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))["data"]


def test_committed_sweep_has_the_documented_shape():
    sweep = committed("sweep")
    n_sizes, n_overlaps = len(export.SIZES), len(export.OVERLAPS)
    assert sweep["embedder"] == "sentence-transformers/all-MiniLM-L6-v2"
    assert sweep["sizes"] == list(export.SIZES)
    assert [s["id"] for s in sweep["strategies"]] == list(CHUNKERS)
    assert len(sweep["questions"]) == 46
    for strategy in CHUNKERS:
        assert set(sweep["metrics"][strategy]) == set(export.METRICS)
        for metric in export.METRICS:
            assert np.array(sweep["metrics"][strategy][metric]).shape == (n_sizes, n_overlaps)
        ranks = np.array(sweep["ranks"][strategy])
        assert ranks.shape == (n_sizes, n_overlaps, 46)
        # the exported metrics are the ones a reader can recompute from the exported ranks
        recall_at_3 = ((ranks > 0) & (ranks <= 3)).mean(axis=2)
        assert np.allclose(recall_at_3, sweep["metrics"][strategy]["recall_at_3"], atol=1e-4)
        assert np.allclose((ranks == 0).mean(axis=2), sweep["metrics"][strategy]["cut"], atol=1e-4)


def test_committed_document_matches_the_chunkers():
    document = committed("document")
    assert [page["id"] for page in document["pages"]] == list(export.SHOWCASE)
    assert len(document["titles"]) == 24
    for page in document["pages"]:
        text = page["text"]
        for strategy, chunker in CHUNKERS.items():
            for i, size in enumerate(document["sizes"]):
                for j, fraction in enumerate(document["overlaps"]):
                    flat = page["chunks"][strategy][i][j]
                    expected = chunker(text, size, round(size * fraction))
                    assert flat == [x for c in expected for x in (c.start, c.end)]
        assert len(page["contexts"][0][0]) == len(page["chunks"]["structure"][0][0]) // 2
        for question in page["questions"]:
            start, end = question["evidence"]
            assert text[start:end] in text
            assert np.array(question["top1"]["fixed"]).shape == (9, 4, 3)
            assert np.array(question["rank"]["fixed"]).shape == (9, 4)


def test_committed_truncation_has_the_documented_shape():
    truncation = committed("truncation")
    assert truncation["max_tokens"] == 256
    assert truncation["limits"] == list(export.LIMITS)
    assert len(truncation["pages"]) == 24
    assert len(truncation["questions"]) == 46
    assert all(len(q["ranks"]) == len(export.LIMITS) for q in truncation["questions"])
    for result in truncation["results"]:
        assert result["seen"]["n"] + result["unseen"]["n"] == 46
    # every page of the handbook is longer than half the limit and some exceed it
    assert max(page["tokens"] for page in truncation["pages"]) > 256


def test_recursive_splitting_leaves_orphan_headings():
    """The count the page quotes: chunks of 60 words that are nothing but a heading line."""
    chunks = [c for doc in load_documents() for c in recursive(doc.text, 60, 0)]
    orphans = [c for c in chunks if re.fullmatch(r"#{1,6} [^\n]*", c.text.strip())]
    assert (len(chunks), len(orphans)) == (168, 31)
