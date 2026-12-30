"""Tests for m07_rag/l08_vector_database_in_use. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import re
import zlib

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m07_rag.l08_vector_database_in_use import export
from lessons.m07_rag.l08_vector_database_in_use.benchmark import cut_out, measure, speakers_with
from lessons.m07_rag.l08_vector_database_in_use.embedder import Line
from lessons.m07_rag.l08_vector_database_in_use.filtered import (
    search_after,
    search_inside,
    search_scan,
)
from lessons.m07_rag.l08_vector_database_in_use.hnsw import HNSW
from lessons.m07_rag.l08_vector_database_in_use.store import (
    PAGE,
    by_paragraph,
    by_words,
    load_pages,
    run,
    run_all,
)


def toy_embed(texts):
    """Word counts in 256 buckets: enough to tell the chunks apart, with no model."""
    out = np.zeros((len(texts), 256))
    for row, text in zip(out, texts):
        for word in re.findall(r"\w+", text.lower()):
            row[zlib.crc32(word.encode()) % 256] += 1
    return out / np.linalg.norm(out, axis=1, keepdims=True)


@pytest.fixture(scope="module")
def index():
    rng = seed_everything(0)
    return HNSW.build(rng.normal(size=(400, 8)), rng, M=8, ef_construction=60)


@pytest.fixture(scope="module")
def queries():
    return seed_everything(1).normal(size=(20, 8))


def test_on_a_line_the_filter_picks_the_nearest_even_numbers():
    points = np.arange(20.0)[:, None]  # row i sits at position i
    line = HNSW.build(points, seed_everything(0), M=4)
    even = np.arange(20) % 2 == 0
    query = np.array([7.2])
    assert search_scan(line, query, even, 3) == [8, 6, 10]
    assert search_inside(line, query, even, 3, ef=5) == [8, 6, 10]
    # The 3 nearest of any kind are 7, 8 and 6: one of them is dropped, and one row is missing.
    assert search_after(line, query, even, 3, ef=3) == [8, 6]


def test_every_way_returns_only_matching_rows(index, queries):
    matches = seed_everything(2).random(400) < 0.1
    for query in queries:
        for found in (
            search_after(index, query, matches, 10, 50),
            search_inside(index, query, matches, 10, 50),
            search_scan(index, query, matches, 10),
        ):
            assert all(matches[row] for row in found)
            assert len(set(found)) == len(found) <= 10


def test_a_rare_condition_empties_the_late_filter(index, queries):
    matches = np.zeros(400, dtype=bool)
    matches[seed_everything(3).permutation(400)[:8]] = True
    after = measure(lambda q: search_after(index, q, matches, 10, 30), index, queries, matches)
    inside = measure(lambda q: search_inside(index, q, matches, 10, 30), index, queries, matches)
    scan = measure(lambda q: search_scan(index, q, matches, 10), index, queries, matches)
    assert after["returned"] < 1.5
    assert inside["returned"] == 8
    assert inside["recall"] > 0.95
    assert scan["distances"] == 8 < inside["distances"]


def test_nobody_matches(index, queries):
    nobody = np.zeros(400, dtype=bool)
    assert search_after(index, queries[0], nobody, 5, 20) == []
    assert search_inside(index, queries[0], nobody, 5, 20) == []
    assert search_scan(index, queries[0], nobody, 5) == []


def test_cutting_nodes_out_leaves_no_link_to_them(index):
    alive = seed_everything(4).random(400) < 0.5
    cut = cut_out(index, alive)
    assert alive[cut.entry]
    for node, layers in enumerate(cut.links):
        assert alive[node] or layers == []
        assert all(alive[other] for layer in layers for other in layer)
    assert sum(len(layer) for layers in index.links for layer in layers) > sum(
        len(layer) for layers in cut.links for layer in layers
    )


def test_speakers_with_takes_whole_speakers_up_to_the_share():
    lines = [Line(str(i), name) for i, name in enumerate("AAAABBBCCD")]
    matches = speakers_with(lines, 0.5, seed_everything(0))
    chosen = {line.speaker for line, hit in zip(lines, matches) if hit}
    assert matches.sum() <= 5
    assert all((line.speaker in chosen) == hit for line, hit in zip(lines, matches))


def test_chunkers_keep_every_word():
    text = load_pages()[PAGE]
    assert " ".join(by_words(text)).split() == text.replace("#", "").split()
    assert len(by_paragraph(text)) == 5
    assert by_paragraph("# T\n\nOne.\n\n## H\n\nTwo.") == ["T. One.", "H. Two."]


@pytest.mark.parametrize("chunker", ["paragraph", "words"])
@pytest.mark.parametrize("edit", ["number", "insert", "cut", "delete"])
def test_naming_rows_by_content_leaves_exactly_the_new_page(chunker, edit):
    result = run(chunker, edit, "content", toy_embed)
    assert {row["state"] for row in result["rows"]} <= {"kept", "new"}
    assert len(result["rows"]) == result["chunks_now"]


def test_what_each_way_of_naming_leaves_behind():
    def states(edit, sync, chunker="paragraph"):
        result = run(chunker, edit, sync, toy_embed)
        return result["embedded"], sorted(row["state"] for row in result["rows"])

    assert states("number", "add") == (5, ["copy"] * 4 + ["new"] * 5 + ["stale"])
    assert states("number", "position") == (1, ["kept"] * 4 + ["new"])
    assert states("cut", "position") == (0, ["kept"] * 4 + ["stale"])
    assert states("delete", "position") == (0, ["stale"] * 5)
    assert states("insert", "position") == (6, ["new"] * 6)
    assert states("insert", "content") == (1, ["kept"] * 5 + ["new"])
    assert states("insert", "content", "words") == (5, ["new"] * 5)


def test_committed_runs_match_the_code():
    committed = read_json(export.LESSON, "sync")["runs"]
    for now, then in zip(run_all(toy_embed), committed, strict=True):
        assert {k: v for k, v in now.items() if k != "found"} == {
            k: v for k, v in then.items() if k != "found"
        }


def test_the_old_time_is_still_found_when_rows_are_only_added():
    runs = read_json(export.LESSON, "sync")["runs"]
    result = next(r for r in runs if (r["edit"], r["sync"]) == ("number", "add"))
    texts = {row["id"]: row["text"] for row in result["rows"]}
    found = " ".join(texts.get(hit["id"], "") for hit in result["found"])
    assert "dinner is at 19:00" in found
    assert "dinner is at 19:30" in found


def test_map_export_is_reproducible():
    first, second = export.build_map(), export.build_map()
    assert first["links"] == second["links"]
    assert first["checks"][5]["found"] == second["checks"][5]["found"]
    committed = read_json(export.LESSON, "map")
    assert committed["links"] == first["links"]
    assert [c["found"] for c in committed["checks"]] == [c["found"] for c in first["checks"]]


def test_numbers_the_page_quotes():
    costs = read_json(export.LESSON, "costs")
    rare = next(row for row in costs["filters"] if row["matching"] == 262)
    assert round(rare["after"]["returned"], 1) == 1.1
    assert rare["inside"]["recall"] > 0.99
    shares = [row["share"] for row in costs["crossings"]]
    assert shares == sorted(shares, reverse=True)
    database = costs["postgres"]
    assert database["off"]["returned"] == 1.36
    assert database["speaker_index"]["recall"] == 1.0
