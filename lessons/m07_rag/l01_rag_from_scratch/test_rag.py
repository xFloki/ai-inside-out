"""Tests for m07_rag/l01_rag_from_scratch. Fast and offline: see lessons/AGENTS.md.

Nothing here loads the embedding model or a language model: the pipeline runs on the
word-counting ``toy_embed`` and on ``ScriptedLLM``.
"""

from __future__ import annotations

import itertools
import json

import numpy as np

from lessons.common.data import repo_root
from lessons.common.export import read_json, read_tensors
from lessons.common.llm import ScriptedLLM
from lessons.m07_rag.l01_rag_from_scratch import export
from lessons.m07_rag.l01_rag_from_scratch.corpus import (
    Document,
    Question,
    load_documents,
    load_questions,
)
from lessons.m07_rag.l01_rag_from_scratch.embedder import toy_embed
from lessons.m07_rag.l01_rag_from_scratch.evaluate import hit_rate, relevant_chunks
from lessons.m07_rag.l01_rag_from_scratch.rag import (
    RAG,
    SYSTEM,
    Chunk,
    build_prompt,
    chunk_corpus,
    cosine_scores,
    top_k,
)
from lessons.m07_rag.l01_rag_from_scratch.record import PRESET_QUESTIONS, RECORDING
from lessons.m07_rag.l01_rag_from_scratch.with_libraries import (
    search_scikit_learn,
    search_sentence_transformers,
)

COMMITTED = repo_root() / "web" / "public" / "data" / export.LESSON


def committed(name: str) -> dict:
    return json.loads((COMMITTED / f"{name}.json").read_text(encoding="utf-8"))["data"]


# ----------------------------------------------------------------------------- corpus


def test_corpus_has_24_documents_and_48_questions():
    documents, questions = load_documents(), load_questions()
    assert len(documents) == 24
    assert all(d.text.startswith(f"# {d.title}\n") for d in documents)
    assert len(questions) == 48
    assert sum(q.evidence is None for q in questions) == 2


def test_every_evidence_quote_occurs_once_in_its_document():
    documents = {d.id: d for d in load_documents()}
    for question in load_questions():
        if question.evidence is not None:
            assert documents[question.doc].text.count(question.evidence) == 1, question.id


# --------------------------------------------------------------------------- chunking


def numbered_document(n_words: int) -> Document:
    return Document("doc", "Numbers", " ".join(f"w{i}" for i in range(n_words)))


def test_chunks_are_windows_of_words_that_share_the_overlap():
    chunks = chunk_corpus([numbered_document(200)], size=80, overlap=20)
    words = [chunk.text.split() for chunk in chunks]
    # A new window starts every 80 - 20 = 60 words: at w0, w60 and w120. The third reaches the end.
    assert [w[0] for w in words] == ["w0", "w60", "w120"]
    assert [len(w) for w in words] == [80, 80, 80]
    assert words[0][-20:] == words[1][:20]
    assert words[1][-20:] == words[2][:20]
    assert words[2][-1] == "w199"


def test_a_short_document_is_one_chunk_and_the_last_window_may_be_shorter():
    assert len(chunk_corpus([numbered_document(10)], size=80, overlap=20)) == 1
    chunks = chunk_corpus([numbered_document(100)], size=80, overlap=20)
    assert [len(chunk.text.split()) for chunk in chunks] == [80, 40]


def test_offsets_reproduce_the_text_and_cover_every_document():
    documents = {d.id: d for d in load_documents()}
    chunks = chunk_corpus(list(documents.values()))
    assert [chunk.id for chunk in chunks] == list(range(len(chunks)))
    for chunk in chunks:
        assert documents[chunk.doc].text[chunk.start : chunk.end] == chunk.text
        assert len(chunk.text.split()) <= 80
    for document in documents.values():
        own = [chunk for chunk in chunks if chunk.doc == document.id]
        assert own[0].start == 0
        assert own[-1].end == len(document.text.rstrip())
        assert all(a.end > b.start for a, b in itertools.pairwise(own))  # neighbours overlap


# -------------------------------------------------------------------------- retrieval


def test_cosine_ranking_matches_a_hand_computed_example():
    vectors = np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]])  # three unit vectors
    query = np.array([1.0, 0.0])
    scores = cosine_scores(query, vectors)
    assert np.allclose(scores, [1.0, 0.0, 0.6])
    assert top_k(scores, 2).tolist() == [0, 2]


def test_top_k_keeps_the_original_order_of_ties():
    assert top_k(np.array([0.5, 0.9, 0.5, 0.9]), 4).tolist() == [1, 3, 0, 2]


def test_toy_embed_gives_unit_vectors_that_depend_only_on_the_words():
    vectors = toy_embed(["the seal sleeps", "Sleeps the SEAL!", "a boat"])
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0)
    assert np.allclose(vectors[0], vectors[1])
    assert not np.allclose(vectors[0], vectors[2])


def test_library_searches_agree_with_the_from_scratch_search():
    rng = np.random.default_rng(0)
    vectors = rng.normal(size=(50, 16)).astype(np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    query = vectors[7] + 0.1 * rng.normal(size=16).astype(np.float32)
    query /= np.linalg.norm(query)
    ours = top_k(cosine_scores(query, vectors), 5).tolist()
    assert ours[0] == 7
    assert search_scikit_learn(query, vectors, 5) == ours
    assert search_sentence_transformers(query, vectors, 5) == ours


# ----------------------------------------------------------------- prompt and answer


def test_prompt_lists_the_chunks_in_order_and_ends_with_the_question():
    chunks = [
        Chunk(0, "a", "Boats", "Boats return\nbefore sunset.", 0, 27),
        Chunk(1, "b", "Water", "Showers last four minutes.", 0, 26),
    ]
    prompt = build_prompt("How long is a shower?", chunks)
    first = prompt.index("[1] Boats: Boats return before sunset.")  # whitespace is flattened
    second = prompt.index("[2] Water: Showers last four minutes.")
    assert first < second < prompt.index("Question: How long is a shower?")


def test_the_whole_pipeline_with_a_scripted_model():
    llm = ScriptedLLM(["The generator failed to start."])
    rag = RAG(load_documents(), toy_embed, llm)
    answer = rag.answer("What does fault code E-417 mean?")

    assert answer.text == "The generator failed to start."
    assert len(answer.chunks) == len(answer.scores) == 4
    assert answer.scores == sorted(answer.scores, reverse=True)
    assert answer.chunks[0].doc == "04_power_system"  # shared words are enough for this one
    # The model was sent exactly one conversation: the instructions, then the prompt.
    (call,) = llm.calls
    assert [m.role for m in call.messages] == ["system", "user"]
    assert call.messages[0].content == SYSTEM
    assert call.messages[1].content == answer.prompt
    assert all(" ".join(chunk.text.split()) in answer.prompt for chunk in answer.chunks)


# ------------------------------------------------------------------------- evaluation


def test_hit_rate_on_a_hand_made_example():
    chunks = [Chunk(0, "a", "A", "the cat sat", 0, 11), Chunk(1, "b", "B", "the dog ran", 0, 11)]
    questions = [
        Question("q1", "plain", "cat?", "sat", "a", "cat sat"),
        Question("q2", "plain", "dog?", "ran", "b", "dog ran"),
        Question("q3", "unanswerable", "bird?", None, None, None),
    ]
    assert relevant_chunks(questions[0], chunks) == [0]
    assert relevant_chunks(questions[2], chunks) == []
    chunk_vectors = np.eye(2)
    question_vectors = np.array(
        [[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]]
    )  # q2 points at the wrong chunk
    assert hit_rate(questions, chunks, chunk_vectors, question_vectors, k=1) == 0.5
    assert hit_rate(questions, chunks, chunk_vectors, question_vectors, k=2) == 1.0


# ----------------------------------------------------------------------------- export


def test_recorded_answers_cover_every_preset_question():
    recording = json.loads(RECORDING.read_text(encoding="utf-8"))
    assert [answer["id"] for answer in recording["answers"]] == list(PRESET_QUESTIONS)
    assert all(answer["rag"] and answer["closed_book"] for answer in recording["answers"])
    assert recording["settings"]["temperature"] == 0.0


def test_export_is_reproducible_with_the_toy_embedder(tmp_data_dir):
    export.write(export.build(toy_embed))
    names = ["corpus.json", "chunks.json", "questions.json", "embeddings.bin"]
    first = [(tmp_data_dir / export.LESSON / name).read_bytes() for name in names]
    export.write(export.build(toy_embed))
    assert [(tmp_data_dir / export.LESSON / name).read_bytes() for name in names] == first

    chunks = read_json(export.LESSON, "chunks")["chunks"]
    tensors = read_tensors(export.LESSON, "embeddings")
    assert tensors["chunks"].shape == (len(chunks), 256)
    assert tensors["questions"].shape == (len(PRESET_QUESTIONS), 256)
    assert len(read_json(export.LESSON, "corpus")["documents"]) == 24


def test_committed_export_has_the_documented_shape():
    chunks = committed("chunks")
    traces = committed("questions")
    n = len(chunks["chunks"])
    assert chunks["embedder"] == {"model": "sentence-transformers/all-MiniLM-L6-v2", "dim": 384}
    assert sum(d["n_chunks"] for d in chunks["documents"]) == n
    assert all(-1 <= c["x"] <= 1 and -1 <= c["y"] <= 1 for c in chunks["chunks"])
    assert [t["id"] for t in traces["questions"]] == list(PRESET_QUESTIONS)
    for trace in traces["questions"]:
        assert len(trace["scores"]) == n
        assert len(trace["top"]) == chunks["settings"]["top_k"]
        assert trace["top"] == top_k(np.array(trace["scores"]), 4).tolist()
        assert trace["hit"] == bool(set(trace["top"]) & set(trace["relevant"]))
        assert trace["prompt_matches_recording"]
        assert all(chunks["chunks"][i]["title"] in trace["prompt"] for i in trace["top"])
    evaluation = traces["evaluation"]
    assert evaluation["n_answerable"] == 46
    assert evaluation["hit_rate"] == sorted(evaluation["hit_rate"])  # more chunks never hurt


def test_committed_scores_are_the_dot_products_of_the_committed_vectors():
    manifest = json.loads((COMMITTED / "embeddings.tensors.json").read_text(encoding="utf-8"))
    blob = (COMMITTED / manifest["file"]).read_bytes()

    def tensor(name: str) -> np.ndarray:
        entry = manifest["tensors"][name]
        raw = blob[entry["offset"] : entry["offset"] + entry["byteLength"]]
        return np.frombuffer(raw, dtype="<f4").reshape(entry["shape"])

    chunk_vectors, question_vectors = tensor("chunks"), tensor("questions")
    assert np.allclose(np.linalg.norm(chunk_vectors, axis=1), 1.0, atol=1e-4)
    for number, trace in enumerate(committed("questions")["questions"]):
        scores = cosine_scores(question_vectors[number], chunk_vectors)
        assert np.allclose(scores, trace["scores"], atol=1e-4)
