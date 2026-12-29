"""Tests for m13_capstones/c01_chat_with_your_documents. Fast and offline: see lessons/AGENTS.md.

No model is loaded: vectors come from the bag-of-words ``toy_embed`` and replies from
``ScriptedLLM`` or from the recording of the real model.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

from lessons.common.data import repo_root
from lessons.common.export import read_json
from lessons.common.llm import ScriptedLLM
from lessons.m13_capstones.c01_chat_with_your_documents import export, ingest
from lessons.m13_capstones.c01_chat_with_your_documents.chat import (
    NOT_FOUND,
    ChatSession,
    build_prompt,
    cited_sources,
    fit_budget,
    standalone_question,
    uncited_sentences,
)
from lessons.m13_capstones.c01_chat_with_your_documents.embedder import toy_embed
from lessons.m13_capstones.c01_chat_with_your_documents.ingest import (
    Chunk,
    Index,
    build_index,
    chunk_document,
    open_index,
    split_sentences,
)
from lessons.m13_capstones.c01_chat_with_your_documents.recorded import RecordedLLM
from lessons.m13_capstones.c01_chat_with_your_documents.retrieve import (
    BM25,
    Retriever,
    reciprocal_rank_fusion,
    tokenize,
)

DATA = repo_root() / "web" / "public" / "data" / export.LESSON

GUIDE = """# Office guide

Welcome to the office.

## Opening hours

The office opens at 9:00. It closes at 17:00 on weekdays.

### Holidays

Holidays are approved by the office manager.

## People

Ana Lopez is the office manager. Her phone number is 555-0142.
"""


def test_chunks_carry_their_heading_path():
    pieces = chunk_document("guide.md", GUIDE)
    assert [(headings, text.split()[0]) for _, headings, text in pieces] == [
        ("Office guide", "Welcome"),
        ("Office guide > Opening hours", "The"),
        ("Office guide > Opening hours > Holidays", "Holidays"),
        ("Office guide > People", "Ana"),  # a level-2 heading closes the level-3 one
    ]


def test_text_right_under_a_heading_is_kept():
    pieces = chunk_document("n.md", "# Notes\nThe code is 1234.\n\n## Trip\nWe leave at nine.")
    assert [(headings, text) for _, headings, text in pieces] == [
        ("Notes", "The code is 1234."),
        ("Notes > Trip", "We leave at nine."),
    ]


def test_a_heading_without_a_blank_line_before_it_starts_a_section():
    pieces = chunk_document("n.md", "# Trip\nWe leave at nine.\n## Budget\nIt costs 40 euros.")
    assert [(headings, text) for _, headings, text in pieces] == [
        ("Trip", "We leave at nine."),
        ("Trip > Budget", "It costs 40 euros."),
    ]


def test_headings_of_the_same_level_never_nest():
    text = "## Printer\n\nOn floor 2.\n\n#### Paper\n\nIn the box.\n\n## Coffee\n\nFree."
    assert [p[1] for p in chunk_document("n.md", text)] == ["Printer", "Printer > Paper", "Coffee"]


def test_a_comment_in_a_code_block_is_not_a_heading():
    pieces = chunk_document("n.md", "# Setup\n\n```\n# install\npip list\n```\n\nDone.")
    assert {p[1] for p in pieces} == {"Setup"}


def test_a_long_list_without_full_stops_is_still_cut():
    text = "# List\n" + "\n".join(f"- item number {i}" for i in range(60))  # 240 words
    pieces = chunk_document("n.md", text)
    assert [len(p[2].split()) for p in pieces] == [80, 80, 80]


def test_long_sections_are_cut_between_sentences():
    text = "# T\n\n" + " ".join(f"Sentence number {i} has exactly seven words." for i in range(10))
    pieces = chunk_document("t.md", text, max_words=20)
    assert len(pieces) == 5  # two sentences of seven words fit in 20 words, three do not
    assert all(piece[2].endswith("words.") for piece in pieces)


def test_index_is_saved_loaded_and_rebuilt_only_when_a_file_changes(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "guide.md").write_text(GUIDE, encoding="utf-8")
    index, rebuilt = open_index(docs, tmp_path / "index", toy_embed)
    assert rebuilt
    assert len(index.chunks) == 4
    again, rebuilt = open_index(docs, tmp_path / "index", toy_embed)
    assert not rebuilt
    assert again.chunks == index.chunks
    assert np.allclose(again.vectors, index.vectors)
    (docs / "new.txt").write_text("The printer is on the second floor.", encoding="utf-8")
    updated, rebuilt = open_index(docs, tmp_path / "index", toy_embed)
    assert rebuilt
    assert len(updated.chunks) == 5


def test_index_is_rebuilt_when_the_chunking_code_changes(tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "guide.md").write_text(GUIDE, encoding="utf-8")
    open_index(docs, tmp_path / "index", toy_embed)
    monkeypatch.setattr(ingest, "MAX_WORDS", 6)
    index, rebuilt = open_index(docs, tmp_path / "index", toy_embed)
    assert rebuilt
    assert len(index.chunks) > 4


def test_text_in_other_languages_is_not_cut_at_accents():
    assert tokenize("¿Cuándo sale el camión?") == ["cuándo", "sale", "el", "camión"]
    assert BM25(["паром уходит", "other"]).scores("паром")[0] > 0
    assert len(split_sentences("Sale a las 9. Él vuelve tarde.")) == 2


def test_bm25_score_by_hand():
    texts = ["red fish", "blue fish", "red red boat"]
    bm25 = BM25(texts)  # lengths 2, 2, 3; mean 7/3
    scores = bm25.scores("boat")
    idf = math.log(1 + (3 - 1 + 0.5) / (1 + 0.5))  # "boat" is in 1 of 3 texts
    norm = 1.5 * (1 - 0.75 + 0.75 * 3 / (7 / 3))
    assert scores[2] == pytest.approx(idf * 1 * 2.5 / (1 + norm))
    assert scores[0] == scores[1] == 0.0
    # a rare word is worth more than a common one
    assert bm25.idf["boat"] > bm25.idf["fish"]


def test_reciprocal_rank_fusion_by_hand():
    fused = reciprocal_rank_fusion([[7, 8, 9], [8, 7, 5]])
    assert fused[7] == pytest.approx(1 / 61 + 1 / 62)
    assert fused[7] == pytest.approx(fused[8])  # first and second place, swapped
    assert fused[9] == pytest.approx(1 / 63)
    assert fused[7] > fused[9] == fused[5]


def make_retriever() -> Retriever:
    return Retriever(build_index({"guide.md": GUIDE}, toy_embed), toy_embed)


def test_hybrid_search_reports_the_rank_in_each_list():
    retriever = make_retriever()
    hits = retriever.search("who is the office manager", k=2)
    assert hits[0].chunk == 3  # "Ana Lopez is the office manager."
    assert hits[0].dense_rank == 1
    assert hits[0].bm25_rank == 1
    assert hits[0].score == pytest.approx(2 / 61)
    assert retriever.keyword("zebra", 5) == []  # no shared word, no keyword result


def test_a_first_message_is_not_rewritten_and_a_follow_up_is():
    silent = ScriptedLLM([])
    assert (
        standalone_question("When does the office open?", [], silent)
        == "When does the office open?"
    )
    assert silent.calls == []

    llm = ScriptedLLM(['"When does the office close on weekdays?"\nExtra line.'])
    history = [("When does the office open?", "At 9:00 [1].")]
    assert (
        standalone_question("And close?", history, llm) == "When does the office close on weekdays?"
    )
    assert "User: When does the office open?" in llm.calls[0].messages[-1].content


def test_prompt_numbers_the_sources_and_the_budget_drops_the_last_ones():
    chunks = [Chunk(i, "f.md", "H", "word " * 40) for i in range(5)]  # about 51 tokens each
    kept = fit_budget(chunks, max_tokens=110)
    assert [c.id for c in kept] == [0, 1]
    assert [c.id for c in fit_budget(chunks, max_tokens=1)] == [0]  # never an empty context
    prompt = build_prompt("Why?", kept)
    assert prompt.startswith("Sources:\n[1] (H) word")
    assert "\n[2] (H) word" in prompt
    assert prompt.endswith("Question: Why?")


def test_citations_are_parsed_and_checked():
    answer = "The office opens at 9:00 [1]. It closes at 17:00 [1][3]. Lunch is free. See [9]."
    assert cited_sources(answer, n_sources=4) == [1, 3]  # [9] does not exist
    assert uncited_sentences(answer, 4) == ["Lunch is free.", "See [9]."]
    assert uncited_sentences("Lunch is at noon [1][9].", 4) == ["Lunch is at noon [1][9]."]
    assert uncited_sentences("It opens at 9:00. [2]", 4) == []  # citation after the full stop
    assert uncited_sentences("Go home. [2] The officer is Bob.", 4) == ["The officer is Bob."]
    assert uncited_sentences(NOT_FOUND, 4) == []
    assert cited_sources("The ferry sails on Fridays [1, 3].", 4) == [1, 3]
    assert uncited_sentences("The ferry sails on Fridays [1, 3].", 4) == []
    assert uncited_sentences("The ferry sails on Fridays [1, 9].", 4) != []


def test_one_turn_end_to_end_and_a_follow_up():
    llm = ScriptedLLM(
        [
            "Holidays are approved by the office manager [1].",
            "Who is the office manager?",  # the rewrite of "Who is that?"
            "Ana Lopez [1].",
        ]
    )
    session = ChatSession(make_retriever(), llm, k=2)
    first = session.ask("Who approves holidays?")
    assert first.question == "Who approves holidays?"
    assert first.sources[0].headings == "Office guide > Opening hours > Holidays"
    assert first.cited == [1]

    second = session.ask("Who is that?")
    assert second.question == "Who is the office manager?"
    assert second.sources[0].text.startswith("Ana Lopez")
    assert second.answer == "Ana Lopez [1]."
    assert session.history == [
        ("Who approves holidays?", "Holidays are approved by the office manager [1]."),
        ("Who is that?", "Ana Lopez [1]."),
    ]
    assert "Sources:\n[1]" in llm.calls[-1].messages[-1].content


def test_exported_conversation_is_consistent():
    data = json.loads((DATA / "conversation.json").read_text(encoding="utf-8"))["data"]
    assert len(data["turns"]) == 6
    assert data["turns"][0]["message"] == data["turns"][0]["question"]
    for turn in data["turns"]:
        assert turn["sources"] == [hit["chunk"] for hit in turn["hits"]][: len(turn["sources"])]
        assert all(str(chunk) in data["chunks"] for chunk in turn["sources"])
        assert all(1 <= n <= len(turn["sources"]) for n in turn["cited"])
        for n, chunk in enumerate(turn["sources"], start=1):
            assert f"[{n}] ({data['chunks'][str(chunk)]['headings']})" in turn["prompt"]
    retrieval = json.loads((DATA / "retrieval.json").read_text(encoding="utf-8"))["data"]
    for hits in retrieval["hits"].values():
        assert hits == sorted(hits)  # a larger k never finds less
        assert hits[-1] <= retrieval["n"] == 46


def test_export_is_reproducible(tmp_data_dir):
    def run_export():
        fallback = ScriptedLLM(default=NOT_FOUND)  # for prompts the real run never saw
        export.main(embed=toy_embed, llm=RecordedLLM(live=fallback, save=False))
        folder = tmp_data_dir / export.LESSON
        return (folder / "conversation.json").read_bytes(), (folder / "retrieval.json").read_bytes()

    assert run_export() == run_export()
    assert len(read_json(export.LESSON, "conversation")["turns"]) == 6


def test_index_roundtrip_keeps_dtype(tmp_path):
    index = build_index({"guide.md": GUIDE}, toy_embed)
    index.save(tmp_path)
    loaded = Index.load(tmp_path)
    assert loaded.vectors.dtype == np.float32
    assert loaded.fingerprint == index.fingerprint


def test_tfidf_from_scikit_learn_agrees_with_bm25_on_the_top_result():
    from lessons.m13_capstones.c01_chat_with_your_documents.with_libraries import keyword_ranking

    retriever = make_retriever()
    texts = [c.indexed_text for c in retriever.index.chunks]
    for query in ("who is the office manager", "when are holidays approved"):
        assert keyword_ranking(texts, query)[0] == retriever.keyword(query, 5)[0]
