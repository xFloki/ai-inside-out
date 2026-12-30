"""Tests for m07_rag/l06_advanced_rag. Fast and offline: see lessons/AGENTS.md.

No model is loaded: vectors come from the bag-of-words ``toy_embed`` and replies from
``ScriptedLLM`` or from the recording of the real model.
"""

from __future__ import annotations

import json

import pytest

from lessons.common.data import repo_root
from lessons.common.export import read_json
from lessons.common.llm import ScriptedLLM
from lessons.m07_rag.l06_advanced_rag import export
from lessons.m07_rag.l06_advanced_rag.advanced_rag import (
    Index,
    baseline,
    hyde,
    multi_hop,
    write_context,
)
from lessons.m07_rag.l06_advanced_rag.corpus import (
    MAX_WORDS,
    Chunk,
    Document,
    build_chunks,
    hops_found,
    load_documents,
    load_questions,
    split_sentences,
)
from lessons.m07_rag.l06_advanced_rag.embedder import toy_embed
from lessons.m07_rag.l06_advanced_rag.recorded import NotRecordedError, RecordedLLM
from lessons.m07_rag.l06_advanced_rag.why import context_ranks

EXPORTED = repo_root() / "web" / "public" / "data" / export.LESSON / "patterns.json"


def tiny_index(texts: list[str]) -> Index:
    chunks = [Chunk(i, "doc", "Title", "", text) for i, text in enumerate(texts)]
    return Index(chunks, texts, toy_embed)


STAFF = [
    "When the dashboard shows E-520, call the technical officer.",  # 0
    "Piotr Zielinski is the technical officer.",  # 1
    "Dinner is at 19:00 in the Main House.",  # 2
    "The dashboard is the screen in the corridor.",  # 3
    "E-204 on the dashboard means an inverter is overheating.",  # 4
    "The ferry sails on Tuesdays and Fridays.",  # 5
]


def test_chunks_are_whole_sentences_under_the_word_limit():
    documents = load_documents()
    chunks = build_chunks(documents)
    assert len({c.doc for c in chunks}) == len(documents) == 24
    for chunk in chunks:
        sentences = split_sentences(chunk.text)
        assert len(chunk.text.split()) <= MAX_WORDS or len(sentences) == 1
        assert not chunk.text.startswith("#")


def test_every_piece_of_evidence_sits_in_one_chunk():
    chunks = build_chunks(load_documents())
    questions = load_questions()
    assert sum(q.kind == "multihop" for q in questions) == 12
    for q in questions:
        assert all(hops_found(q, chunks)), q.id
        assert len(q.hops) == (2 if q.kind == "multihop" else 0 if q.answer is None else 1)


def test_search_returns_the_most_similar_chunk_first():
    index = tiny_index(STAFF)
    (best, score), *_ = index.search("at what time is dinner", k=3)
    assert best == 2
    assert 0 < score <= 1.0 + 1e-6


def test_hyde_searches_with_the_made_up_answer_not_the_question():
    index = tiny_index(STAFF)
    passage = "The technical officer is Anna Example."
    llm = ScriptedLLM([passage])
    retrieval = hyde("Who fixes things?", index, llm, k=2)
    assert retrieval.queries == [passage]
    assert retrieval.results == index.search(passage, 2)
    assert retrieval.results[0][0] == 1  # the invented name is wrong, the neighbors are right
    assert "Who fixes things?" in llm.calls[0].messages[-1].content


def test_context_sentence_puts_back_the_subject_a_chunk_lost():
    question = "How many people does Kittiwake carry?"
    chunk = "She carries eight people."
    distractor = "Kittiwake is fast."
    plain = tiny_index([chunk, distractor])
    assert plain.search(question, 1)[0][0] == 1  # the distractor wins on the shared word

    page = Document("10_boats", "Boats", f"RV Kittiwake is a boat. {chunk}")
    context = write_context(plain.chunks[0], page, ScriptedLLM(["About the boat RV Kittiwake."]))
    contextual = tiny_index([f"{context} {chunk}", distractor])
    assert contextual.search(question, 1)[0][0] == 0


def test_a_chunk_can_climb_because_only_its_rivals_got_a_context():
    texts = ["red boat", "blue boat boat", "green lamp"]
    chunks = [Chunk(i, "doc", "Title", "", text) for i, text in enumerate(texts)]
    contexts = ["", "a long note about paint", ""]
    ranks = context_ranks(0, "boat", chunks, contexts, toy_embed)
    assert ranks == {"nobody": 2, "only it": 2, "only the others": 1, "everybody": 1}


def test_multi_hop_finds_the_second_fact_with_a_follow_up_query():
    index = tiny_index(STAFF)
    question = "What is the name of the person to call when the dashboard shows E-520?"
    first = baseline(question, index, k=3)
    assert 0 in [i for i, _ in first.results]
    assert 1 not in [i for i, _ in first.results]  # one search does not reach the name

    llm = ScriptedLLM(["Next search: who is the technical officer"])
    retrieval = multi_hop(question, index, llm, k=3, k_first=2)
    ids = [i for i, _ in retrieval.results]
    assert retrieval.queries == [question, "who is the technical officer"]
    assert ids[:2] == [i for i, _ in first.results[:2]]
    assert 1 in ids
    assert len(ids) == len(set(ids)) == 3
    assert "call the technical officer" in llm.calls[0].messages[-1].content  # it read the notes


def test_multi_hop_stops_when_the_model_says_done():
    index = tiny_index(STAFF)
    retrieval = multi_hop("At what time is dinner?", index, ScriptedLLM(["DONE"]), k=3)
    assert retrieval.queries == ["At what time is dinner?"]
    assert retrieval.results == index.search("At what time is dinner?", 3)


def test_recorded_llm_replays_and_records(tmp_path):
    path = tmp_path / "recording.json"
    recorder = RecordedLLM(path, live=ScriptedLLM(["a reply from the live model"]))
    assert recorder.complete("a new prompt") == "a reply from the live model"

    replay = RecordedLLM(path)  # no live model: answers come from the file
    assert replay.complete("a new prompt") == "a reply from the live model"
    with pytest.raises(NotRecordedError):
        replay.complete("a prompt nobody recorded")


def test_exported_summary_matches_the_exported_runs():
    """Recount the page's table from the page's own per-question results."""
    data = json.loads(EXPORTED.read_text(encoding="utf-8"))["data"]
    questions = {q["id"]: q for q in data["questions"]}
    assert len(questions) == 58
    for pattern in data["patterns"]:
        runs = data["runs"][pattern]
        for qid, run in runs.items():
            assert len(run["results"]) == data["k"]
            for hop_index, hop in enumerate(questions[qid]["hops"]):
                texts = [data["chunks"][r["chunk"]] for r in run["results"]]
                found = any(
                    c["doc"] == hop["doc"] and any(e in c["text"] for e in hop["evidence"])
                    for c in texts
                )
                assert found == run["found"][hop_index]
            assert run["hit"] == all(run["found"])
        for kind in data["kinds"]:
            hits = [runs[q]["hit"] for q in runs if questions[q]["kind"] == kind]
            assert data["summary"][pattern][kind] == {"hits": sum(hits), "n": len(hits)}


def test_export_is_reproducible(tmp_data_dir):
    """The whole export, with word-count vectors and recorded replies, twice."""

    def run_export():
        fallback = ScriptedLLM(default="DONE")  # for follow-up prompts the real run never saw
        export.main(embed=toy_embed, llm=RecordedLLM(live=fallback, save=False))
        return (tmp_data_dir / export.LESSON / "patterns.json").read_bytes()

    assert run_export() == run_export()
    data = read_json(export.LESSON, "patterns")
    assert len(data["chunks"]) == len(build_chunks(load_documents()))
    assert set(data["runs"]) == {"baseline", "hyde", "contextual", "multi_hop"}


def test_readme_table_matches_the_exported_numbers():
    summary = json.loads(EXPORTED.read_text(encoding="utf-8"))["data"]["summary"]
    readme = (repo_root() / "lessons" / export.LESSON / "README.md").read_text(encoding="utf-8")
    kinds = ["keyword", "paraphrase", "plain", "multihop", "all"]
    for pattern, by_kind in summary.items():
        shares = [by_kind[kind]["hits"] / by_kind[kind]["n"] for kind in kinds]
        row = f"{pattern:<12}" + "".join(f"{share:>16.0%}" for share in shares)
        assert row in readme, f"README row for {pattern} is out of date: expected {row!r}"
