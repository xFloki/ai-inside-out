"""Tests a learner can check by hand, and the claims of the page against the exported data."""

from __future__ import annotations

import json

import networkx as nx
import numpy as np
import pytest

from lessons.common.data import repo_root
from lessons.common.llm import Message, ScriptedLLM
from lessons.m07_rag.l10_graph_rag.corpus import load_chunks, load_questions
from lessons.m07_rag.l10_graph_rag.embedder import toy_embed, toy_scores
from lessons.m07_rag.l10_graph_rag.evaluate import METHODS, build_experiment
from lessons.m07_rag.l10_graph_rag.extract import Fact, extract, parse_facts
from lessons.m07_rag.l10_graph_rag.graph_rag import Graph, GraphSearch, walk
from lessons.m07_rag.l10_graph_rag.hybrid import HybridSearch, fuse, rerank
from lessons.m07_rag.l10_graph_rag.loop import search_twice
from lessons.m07_rag.l10_graph_rag.recorded import NotRecordedError, RecordedLLM
from lessons.m07_rag.l10_graph_rag.with_libraries import pagerank_scores

DATA = repo_root() / "web" / "public" / "data" / "m07_rag" / "l10_graph_rag"

# The example of the page: 0 = "Medical care", 1 = "Boats", 2 = "Getting here".
TINY = [
    Fact("defibrillator", "is on board", "kittiwake", 0),
    Fact("kittiwake", "has length", "8.5 metres", 1),
    Fact("ferry", "leaves on", "fridays", 2),
]


def load(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))["data"]


@pytest.fixture(scope="module")
def methods() -> dict:
    return load("methods")


@pytest.fixture(scope="module")
def walks() -> dict:
    return load("walks")


# --------------------------------------------------------------------------- extraction


def test_parse_keeps_only_complete_facts_and_one_spelling() -> None:
    reply = (
        "Facts:\nThe Lantern | carries | radio antennas.\nno bars here\na | b\nLantern | is | \n"
    )
    assert parse_facts(reply, 7) == [Fact("lantern", "carries", "radio antennas", 7)]


def test_extract_sends_title_heading_and_text() -> None:
    chunk = load_chunks()[1]
    llm = ScriptedLLM(["Ingrid Solvang | set up | camp"])
    assert extract(chunk, 1, llm) == [Fact("ingrid solvang", "set up", "camp", 1)]


# --------------------------------------------------------------------------- the walk


def test_graph_links_things_and_paragraphs() -> None:
    graph = Graph(TINY, 3)
    node = graph.node
    assert graph.links[node["defibrillator"], node["kittiwake"]] == 1
    assert graph.links[0, node["defibrillator"]] == 1
    assert graph.links[1, node["defibrillator"]] == 0
    np.testing.assert_array_equal(graph.links, graph.links.T)
    assert graph.links[node["kittiwake"]].sum() == 4  # the "4 links" of the page


def test_two_steps_by_hand() -> None:
    """The table under "Intuition"."""
    graph = Graph(TINY, 3)
    start = np.zeros(len(graph.links))
    start[graph.node["defibrillator"]] = 1
    places = [
        graph.node["defibrillator"],
        graph.node["kittiwake"],
        0,
        1,
        graph.node["8.5 metres"],
        2,
    ]
    expected = {
        0: [1, 0, 0, 0, 0, 0],
        1: [0.5, 0.25, 0.25, 0, 0, 0],
        2: [0.594, 0.188, 0.156, 0.031, 0.031, 0],
        50: [0.567, 0.2, 0.167, 0.033, 0.033, 0],
    }
    for steps, row in expected.items():
        np.testing.assert_allclose(walk(graph.links, start, steps=steps)[places], row, atol=6e-4)


def test_walk_agrees_with_networkx() -> None:
    graph = Graph(TINY, 3)
    start = np.zeros(len(graph.links))
    start[graph.node["kittiwake"]] = 0.75
    start[2] = 0.25
    ours = walk(graph.links, start)
    theirs = nx.pagerank(
        nx.from_numpy_array(graph.links),
        alpha=0.5,
        personalization=dict(enumerate(start)),
        tol=1e-12,
    )
    np.testing.assert_allclose(ours, [theirs[i] for i in range(len(ours))], atol=1e-8)
    assert ours.sum() == pytest.approx(1)


def test_library_version_runs() -> None:
    scores = pagerank_scores([("a", "b"), ("b", "c"), ("d", "e")], {"a": 1.0})
    assert scores["b"] > scores["c"] > 0
    assert scores["d"] == pytest.approx(0, abs=1e-9)


def test_node_without_links_goes_back_to_the_start() -> None:
    visits = walk(np.array([[0.0]]), np.array([1.0]))
    assert visits == pytest.approx([1.0])


def test_search_finds_the_paragraph_that_shares_no_words() -> None:
    result = GraphSearch(Graph(TINY[:2], 2), toy_embed).search("which boat has a defibrillator")
    assert result.chunks[0] == 0
    assert 1 in result.chunks


# --------------------------------------------------------------------------- the rivals


def test_fuse_prefers_what_both_lists_have() -> None:
    assert fuse([3, 1], [2, 1])[0] == 1


def test_rerank_sorts_the_pool() -> None:
    texts = ["fuel", "boats and fuel", "boats"]
    assert rerank("boats and fuel", [0, 2, 1], texts, toy_scores)[0] == 1


def test_second_search_adds_to_the_first() -> None:
    hybrid = HybridSearch(["call the medic", "leila is the medic", "the ferry", "tea"], toy_embed)
    ranking, query = search_twice("whom do I call", hybrid, ScriptedLLM(["leila medic"]))
    assert query == "leila medic"
    assert ranking[0] == 0
    assert 1 in ranking
    assert len(ranking) == len(set(ranking))
    assert search_twice("whom do I call", hybrid, ScriptedLLM(["DONE"]))[1] == ""


# --------------------------------------------------------------------------- questions and recording


def test_every_quote_is_in_the_handbook() -> None:
    chunks = load_chunks()
    questions = load_questions()
    assert [sum(q.kind == k for q in questions) for k in ("one", "two_hop", "list")] == [46, 24, 10]
    for question in questions:
        for quotes in question.evidence:
            for quote in quotes:
                assert sum(quote in c.text for c in chunks) == 1, (question.id, quote)


def test_recording_covers_the_lesson_and_refuses_new_prompts() -> None:
    llm = RecordedLLM()
    experiment = build_experiment(toy_embed, toy_scores, llm)
    graph = experiment.graph.graph
    assert (len(graph.facts), len(graph.things)) == (909, 992)
    for method in ("hybrid", "rerank", "facts", "graph"):
        ranking = experiment.run(method, "What is RV Kittiwake used for?")
        assert len(ranking) == len(set(ranking)) > 5
    with pytest.raises(NotRecordedError):
        llm.chat([Message.user("never sent")])


# --------------------------------------------------------------------------- what the page says


def test_totals_of_the_page(methods: dict) -> None:
    totals = {m: [methods["totals"][m][k] for k in ("one", "two_hop", "list")] for m in METHODS}
    assert [totals[m][0] for m in METHODS] == [42, 46, 40, 38, 38]
    assert [totals[m][1] for m in METHODS] == [11, 16, 15, 10, 14]
    assert [round(totals[m][2] * 10) for m in METHODS] == [68, 81, 73, 89, 92]
    assert methods["graph"] == {"facts": 909, "things": 992, "once": 869, "similar": 141}
    build = methods["build"]
    assert build["calls"] == 114
    assert build["minutes"] == 28
    assert build["input_tokens"] + build["output_tokens"] == 43_735
    assert sum(len(c["text"].split()) for c in methods["chunks"]) == 5558


def test_lost_questions_mostly_miss_the_second_paragraph(methods: dict) -> None:
    lost = [
        [c in q["top"]["graph"] for c in q["evidence"]]
        for q in methods["questions"]
        if q["kind"] == "two_hop" and q["score"]["graph"] == 0
    ]
    assert len(lost) == 10
    assert lost.count([True, False]) == 8


def test_kittiwake_is_reached_through_another_name(methods: dict, walks: dict) -> None:
    question = next(q for q in methods["questions"] if q["id"] == "l04")
    silent = [c for c in question["evidence"] if "Kittiwake" not in methods["chunks"][c]["text"]]
    assert len(silent) == 2
    assert set(silent) <= set(question["top"]["graph"])
    facts = walks["walks"]["l04"]["facts"]
    assert not {f["chunk"] for f in facts} & set(silent)
    named = [f for f in facts if f["text"][2] in ("dive boat", "fast boat")]
    assert len(named) == 2
    assert {methods["chunks"][f["chunk"]]["title"] for f in named} == {"Boats"}


def test_joining_names_is_not_what_helps(methods: dict) -> None:
    """The pitfall "One thing, several names"."""
    one = {name: row["one"] for name, row in methods["names"].items()}
    assert one == {"as it is": 38, "nodes": 38, "facts": 40, "similar": 38}
    assert {row["two_hop"] for row in methods["names"].values()} == {14}


def test_the_start_decides(methods: dict) -> None:
    """The pitfall "Expecting the links to fix a bad start"."""
    rows = methods["bridges"].values()
    assert len(rows) == 8
    near = methods["one_link_away"]
    won = [q["id"] for q in methods["questions"] if near.get(q["id"]) and q["score"]["graph"] == 1]
    assert sum(q["score"]["graph"] == 1 for q in methods["questions"] if q["id"] in near) == 14
    assert len(won) == 14
    assert sum(near[name] for name in methods["bridges"]) == 3
    assert sum(row["link"] <= 5 for row in rows) == 0
    assert sum(row["start"] <= 5 for row in rows) == 7


def test_a_perfect_bridge_and_a_start_on_it() -> None:
    """The two repairs on a graph small enough to check: a - 0, a - b - c - 1."""
    links = np.zeros((6, 6))  # paragraphs 0 and 1, things a b c, and the bridge
    for x, y in ((2, 0), (2, 3), (3, 4), (4, 1)):
        links[x, y] = links[y, x] = 1.0
    start = np.eye(6)[2]
    far = walk(links, start)[1]
    links[5, [0, 1]] = links[[0, 1], 5] = 1.0
    near = walk(links, start)[1]
    assert far < near < walk(links, (start + np.eye(6)[5]) / 2)[1]


def test_skipped_name(methods: dict) -> None:
    graph = build_experiment(toy_embed, toy_scores, RecordedLLM()).graph.graph
    assert not any("bertha" in thing for thing in graph.things)
    bertha = next(q for q in methods["questions"] if q["question"] == "What is Old Bertha?")
    assert (bertha["score"]["hybrid"], bertha["score"]["graph"]) == (1, 0)


def test_one_ship_has_four_names() -> None:
    graph = build_experiment(toy_embed, toy_scores, RecordedLLM()).graph.graph
    assert {"ferry", "petrel", "mv petrel", "friday ferry"} <= set(graph.things)
