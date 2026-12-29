"""Tests for m07_rag/l03_vector_search. Fast and offline: see lessons/AGENTS.md.

No test loads the embedding model. They use small random arrays, and the last ones check
the files that export.py committed under web/public/data/.
"""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m07_rag.l03_vector_search import export
from lessons.m07_rag.l03_vector_search.benchmark import (
    ground_truth,
    layer_sizes,
    mean_recall,
    run_benchmark,
)
from lessons.m07_rag.l03_vector_search.exact import (
    ExactIndex,
    nearest,
    pairwise_squared_distances,
    recall_at_k,
    squared_distances,
)
from lessons.m07_rag.l03_vector_search.hnsw import HNSW
from lessons.m07_rag.l03_vector_search.ivf import IVFIndex, kmeans
from lessons.m07_rag.l03_vector_search.pq import PQIndex, rerank
from lessons.m07_rag.l03_vector_search.with_libraries import clustered_vectors, sklearn_exact


@pytest.fixture(scope="module")
def data() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """1,500 clustered unit vectors in 32 dimensions, 40 queries, and their true neighbours."""
    rng = make_rng(1)
    vectors, queries = clustered_vectors(rng, 1500), clustered_vectors(rng, 40)
    return vectors, queries, ground_truth(vectors, queries, 10)


@pytest.fixture(scope="module")
def hnsw(data) -> HNSW:
    return HNSW.build(data[0], make_rng(2), M=8, ef_construction=60)


# ------------------------------------------------------------------------- exact


def test_exact_search_matches_a_hand_computed_case():
    vectors = np.array([[0.0, 0.0], [3.0, 4.0], [1.0, 0.0]])
    index = ExactIndex(vectors)
    ids, distances = index.search(np.array([0.0, 0.0]), k=2)
    assert ids.tolist() == [0, 2]
    assert distances.tolist() == [0.0, 1.0]  # squared distances; the far point is at 3² + 4² = 25
    assert index.n_dist == 3  # brute force looks at every vector


def test_ties_go_to_the_lower_id():
    assert nearest(np.array([2.0, 1.0, 1.0, 0.5]), 3).tolist() == [3, 1, 2]


def test_pairwise_distances_match_the_direct_formula():
    rng = make_rng(0)
    a, b = rng.normal(size=(5, 7)), rng.normal(size=(4, 7))
    direct = np.stack([squared_distances(row, b) for row in a])
    assert np.allclose(pairwise_squared_distances(a, b), direct)


def test_exact_search_agrees_with_scikit_learn(data):
    vectors, queries, truth = data
    assert np.array_equal(truth, sklearn_exact(vectors, queries, 10))


def test_squared_distance_ranks_unit_vectors_like_cosine(data):
    vectors, queries, _ = data
    by_distance = nearest(squared_distances(queries[0], vectors), 10)
    by_cosine = np.argsort(-(vectors @ queries[0]), kind="stable")[:10]
    assert np.array_equal(by_distance, by_cosine)


# --------------------------------------------------------------------------- IVF


def test_kmeans_separates_two_obvious_clusters():
    rng = make_rng(0)
    left = rng.normal(size=(50, 2)) * 0.1 + [-5.0, 0.0]
    right = rng.normal(size=(50, 2)) * 0.1 + [5.0, 0.0]
    centroids, assignment = kmeans(np.concatenate([left, right]), 2, rng)
    assert sorted(np.round(centroids[:, 0]).tolist()) == [-5.0, 5.0]
    assert len(set(assignment[:50].tolist())) == 1
    assert assignment[0] != assignment[-1]


def test_ivf_probing_every_list_is_exact_and_costs_more_than_brute_force(data):
    vectors, queries, truth = data
    ivf = IVFIndex(vectors, 30, make_rng(0))
    for query, expected in zip(queries, truth):
        ids, _ = ivf.search(query, 10, nprobe=30)
        assert np.array_equal(ids, expected)
    assert ivf.n_dist == len(queries) * (30 + len(vectors))  # centroids, then every vector


def test_ivf_recall_rises_with_nprobe_and_cost_is_counted(data):
    vectors, queries, truth = data
    ivf = IVFIndex(vectors, 30, make_rng(0))
    assert sum(len(ids) for ids in ivf.lists) == len(vectors)  # every vector is in one list
    recalls, costs = [], []
    for nprobe in (1, 3, 10):
        ivf.n_dist = 0
        recalls.append(
            mean_recall(lambda q, p=nprobe: ivf.search(q, 10, nprobe=p)[0], queries, truth)
        )
        costs.append(ivf.n_dist)
    assert recalls == sorted(recalls)
    assert costs == sorted(costs)
    assert costs[0] < len(queries) * len(vectors) / 5  # one list is a small part of the data
    assert recalls[-1] > 0.9

    ivf.n_dist = 0
    probed = ivf.probe_order(queries[0])[:1]
    ivf.n_dist = 0
    ivf.search(queries[0], 10, nprobe=1)
    assert ivf.n_dist == 30 + len(ivf.lists[probed[0]])


# -------------------------------------------------------------------------- HNSW


def test_hnsw_links_respect_the_limits(hnsw):
    for node, layers in enumerate(hnsw.links):
        assert len(layers) == hnsw.levels[node] + 1
        for layer, linked in enumerate(layers):
            assert len(linked) <= (hnsw.M0 if layer == 0 else hnsw.M)
            assert node not in linked
            assert len(set(linked)) == len(linked)
            assert all(hnsw.levels[other] >= layer for other in linked)


def test_hnsw_layers_thin_out_by_about_a_factor_of_M(hnsw):
    sizes = layer_sizes(hnsw)
    assert sizes[0] == len(hnsw.vectors)
    assert sizes == sorted(sizes, reverse=True)
    assert 0.5 / hnsw.M < sizes[1] / sizes[0] < 2.0 / hnsw.M
    assert hnsw.levels[hnsw.entry] == len(sizes) - 1  # the entry point is on the top layer


def test_hnsw_recall_is_high_rises_with_ef_and_costs_less_than_brute_force(data, hnsw):
    vectors, queries, truth = data
    recalls, costs = [], []
    for ef in (10, 40, 160):
        hnsw.n_dist = 0
        recalls.append(mean_recall(lambda q, e=ef: hnsw.search(q, 10, ef=e)[0], queries, truth))
        costs.append(hnsw.n_dist / len(queries))
    assert recalls == sorted(recalls)
    assert costs == sorted(costs)
    assert recalls[0] > 0.5  # even a beam of 10 finds most neighbours
    assert recalls[-1] > 0.97
    assert costs[1] < len(vectors) / 2  # ef = 40 looks at well under half of the vectors


def test_hnsw_finds_a_stored_vector_exactly(hnsw):
    ids, distances = hnsw.search(hnsw.vectors[123], k=1, ef=40)
    assert ids.tolist() == [123]
    assert distances[0] == 0.0


def test_hnsw_results_are_sorted_and_distances_are_true(data, hnsw):
    vectors, queries, _ = data
    ids, distances = hnsw.search(queries[0], k=10, ef=50)
    assert np.allclose(distances, squared_distances(queries[0], vectors[ids]))
    assert distances.tolist() == sorted(distances.tolist())


def test_select_neighbours_prefers_spread_over_closeness():
    # Query at the origin. Nodes 0 and 1 are close to each other on the right; node 2 is on the
    # left and farther. Taking the two nearest would pick 0 and 1; the heuristic drops 1,
    # because 1 is closer to 0 than to the query, and keeps the link that points the other way.
    vectors = np.array([[1.0, 0.0], [1.2, 0.1], [-1.5, 0.0]])
    index = HNSW(vectors, make_rng(0), M=2)
    query = np.zeros(2)
    candidates = sorted(zip(squared_distances(query, vectors).tolist(), range(3)))
    assert [node for _, node in index.select_neighbours(candidates, 2)] == [0, 2]


def test_recorded_trace_matches_the_search(data):
    vectors, queries, _ = data
    index = export.RecordingHNSW.build(vectors[:400], make_rng(3), M=6, ef_construction=40)
    expected, _ = index.search(queries[0], k=5, ef=12)
    result, trace = index.traced_search(queries[0], k=5, ef=12)
    assert result == expected.tolist()
    assert trace[-1]["results"][:5] == result
    counts = [step["n_dist"] for step in trace]
    assert counts == sorted(counts)
    assert counts[0] == 1 + len(trace[0]["evaluated"])  # the entry point, then its neighbours
    layers = [step["layer"] for step in trace]
    assert layers == sorted(layers, reverse=True)
    assert layers[-1] == 0
    assert all(len(step["results"]) == 1 for step in trace if step["layer"] > 0)  # greedy above


# ---------------------------------------------------------------------------- PQ


def test_pq_distance_is_the_exact_distance_to_the_decoded_vector(data):
    vectors, queries, _ = data
    pq = PQIndex(vectors, 8, make_rng(0), n_centroids=32, n_iter=5)
    assert pq.codes.shape == (len(vectors), 8)
    assert pq.codes.dtype == np.uint8
    ids, estimated = pq.search(queries[0], k=20)
    decoded = pq.reconstruct(ids)
    assert np.allclose(estimated, squared_distances(queries[0], decoded), atol=1e-5)
    assert pq.n_lookups == len(vectors) * 8


def test_pq_distance_table_by_hand():
    # Two pieces of one dimension each, two centroids per piece.
    vectors = np.array([[0.0, 10.0], [0.0, 10.0], [4.0, 20.0], [4.0, 20.0]], dtype=np.float32)
    pq = PQIndex(vectors, 2, make_rng(0), n_centroids=2, n_iter=3)
    assert sorted(pq.codebooks[0].ravel().tolist()) == [0.0, 4.0]
    assert sorted(pq.codebooks[1].ravel().tolist()) == [10.0, 20.0]
    table = pq.distance_table(np.array([1.0, 12.0], dtype=np.float32))
    assert sorted(table[0].tolist()) == [1.0, 9.0]  # (1 - 0)², (1 - 4)²
    assert sorted(table[1].tolist()) == [4.0, 64.0]  # (12 - 10)², (12 - 20)²
    ids, distances = pq.search(np.array([1.0, 12.0], dtype=np.float32), k=1)
    assert ids.tolist() == [0]
    assert distances.tolist() == [5.0]  # 1 + 4


def test_pq_estimates_follow_true_distances_and_improve_with_more_bytes(data):
    vectors, queries, truth = data
    true = squared_distances(queries[0], vectors)
    correlations, recalls = [], []
    for pieces in (4, 16):
        pq = PQIndex(vectors, pieces, make_rng(0), n_centroids=64, n_iter=5)
        estimated = pq.distance_table(queries[0])[np.arange(pieces), pq.codes].sum(axis=1)
        correlations.append(np.corrcoef(true, estimated)[0, 1])
        recalls.append(mean_recall(lambda q, pq=pq: pq.search(q, 10)[0], queries, truth))
    assert correlations[0] > 0.8
    assert correlations[1] > correlations[0]
    assert recalls[1] > recalls[0]


def test_reranking_a_short_list_recovers_recall(data):
    vectors, queries, truth = data
    pq = PQIndex(vectors, 8, make_rng(0), n_centroids=64, n_iter=5)
    raw = mean_recall(lambda q: pq.search(q, 10)[0], queries, truth)
    reranked = mean_recall(
        lambda q: rerank(q, pq.search(q, 100)[0], vectors, 10)[0], queries, truth
    )
    assert reranked > raw
    assert reranked > 0.9


def test_recall_at_k():
    assert recall_at_k(np.array([1, 2, 3, 9]), np.array([1, 2, 3, 4])) == 0.75


# ------------------------------------------------------------------------ export


def test_voronoi_cells_tile_the_unit_square():
    centroids = make_rng(0).uniform(0.1, 0.9, size=(9, 2))
    total = 0.0
    for c in range(len(centroids)):
        polygon = np.array(export.voronoi_cell(centroids, c))
        x, y = polygon[:, 0], polygon[:, 1]
        total += 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))  # shoelace
        centre = polygon.mean(axis=0)
        assert squared_distances(centre, centroids).argmin() == c
    assert total == pytest.approx(1.0, abs=2e-3)


def test_export_is_reproducible(tmp_data_dir):
    rng = make_rng(0)
    vectors, queries = clustered_vectors(rng, 400, dim=16), clustered_vectors(rng, 10, dim=16)
    small, _ = run_benchmark(
        vectors,
        queries,
        rng,
        n_lists=10,
        nprobes=(1, 10),
        hnsw_Ms=(6,),
        ef_construction=30,
        efs=(10, 40),
        pq_pieces=(4,),
        pq_centroids=16,
        rerank_depth=30,
        scaling_sizes=(200, 400),
        scaling_ef=20,
    )
    assert small["ivf"]["curve"][-1]["recall"] == 1.0
    assert [p["n"] for p in small["scaling"]["points"]] == [200, 400]

    export.main(benchmark=small)
    folder = tmp_data_dir / export.LESSON
    first = {path.name: path.read_bytes() for path in sorted(folder.iterdir())}
    assert sorted(first) == ["benchmark.json", "cells.json", "graph.json"]
    export.main(benchmark=small)
    assert {path.name: path.read_bytes() for path in sorted(folder.iterdir())} == first


def test_committed_graph_replays_to_the_recorded_traces():
    """What the page's TypeScript port must do: search the exported graph, get the same steps."""
    graph = read_json(export.LESSON, "graph")
    points = np.array(graph["points"])
    params = graph["params"]
    assert len(points) == len(graph["levels"]) == len(graph["links"]) == 300
    assert graph["nodes_per_layer"][0] == 300
    assert len(graph["queries"]) == len(export.PRESET_QUERIES)

    index = export.RecordingHNSW(points, make_rng(0), M=params["M"])
    index.levels, index.links, index.entry = graph["levels"], graph["links"], graph["entry"]
    exact = ExactIndex(points)
    for recorded in graph["queries"]:
        query = np.array(recorded["point"])
        result, trace = index.traced_search(query, params["k"], params["ef"])
        assert result == recorded["result"]
        assert trace == recorded["trace"]
        assert exact.search(query, params["k"])[0].tolist() == recorded["exact"]
        for check in recorded["checks"]:
            ids, other = index.traced_search(query, params["k"], check["ef"])
            assert (ids, index.n_dist, len(other)) == (
                check["result"],
                check["n_dist"],
                check["n_steps"],
            )
        assert recorded["n_dist"] < len(points)  # far fewer comparisons than brute force


def test_committed_cells_and_benchmark_have_the_documented_shape():
    cells = read_json(export.LESSON, "cells")
    assert len(cells["centroids"]) == len(cells["polygons"]) == cells["n_lists"]
    assert len(cells["assignment"]) == 300
    assert len(cells["pq"]["codes"]) == 300
    assert np.array(cells["pq"]["codebooks"]).shape == (2, cells["pq"]["n_centroids"])
    for query in cells["queries"]:
        assert sorted(query["probe_order"]) == list(range(cells["n_lists"]))
        assert [r["nprobe"] for r in query["results"]] == [1, 2, 3]

    benchmark = read_json(export.LESSON, "benchmark")
    assert (benchmark["n"], benchmark["dim"], benchmark["k"]) == (10_000, 384, 10)
    assert benchmark["ivf"]["curve"][-1]["recall"] == 1.0
    for graph in benchmark["hnsw"]:
        recalls = [p["recall"] for p in graph["curve"]]
        costs = [p["distance_computations"] for p in graph["curve"]]
        assert recalls == sorted(recalls)
        assert costs == sorted(costs)
        assert recalls[-1] > 0.98
        assert costs[-1] < benchmark["n"]
    assert [p["bytes_per_vector"] for p in benchmark["pq"]["curve"]] == [8, 16, 32, 48, 96]
    assert all(p["recall_reranked"] >= p["recall"] for p in benchmark["pq"]["curve"])
    assert len(benchmark["examples"]) == 5
