"""Tests for m12_production_and_responsibility/l01_serving. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

from itertools import pairwise
from types import SimpleNamespace

import pytest

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m12_production_and_responsibility.l01_serving import export
from lessons.m12_production_and_responsibility.l01_serving.serving import (
    MEASURED,
    Request,
    dollars_per_million,
    make_requests,
    prefill_ms,
    serve_continuous,
    serve_static,
    step_ms,
    summarize,
)
from lessons.m12_production_and_responsibility.l01_serving.with_libraries import time_stream


def test_speed_goes_through_the_measured_points():
    for point in MEASURED["decode"]:
        assert step_ms(point["batch"]) == pytest.approx(point["ms"])
    assert step_ms(3) == pytest.approx((step_ms(2) + step_ms(4)) / 2)


def test_a_batch_costs_more_time_but_much_less_per_token():
    assert step_ms(8) > step_ms(1)
    assert step_ms(8) < 8 * step_ms(1) / 3


@pytest.mark.parametrize("serve", [serve_static, serve_continuous])
def test_one_request_alone_by_hand(serve):
    # Prefill gives token 1, then two steps of a batch of one give tokens 2 and 3.
    (request,) = serve([Request(0.0, 128, 3)], slots=4)
    assert request.first == pytest.approx(prefill_ms(128))
    assert request.end == pytest.approx(prefill_ms(128) + 2 * step_ms(1))


def test_static_batching_makes_a_late_request_wait_for_the_longest_answer():
    def two():
        return [Request(0.0, 64, 100), Request(1.0, 64, 5)]

    late_static = serve_static(two(), slots=2)[1]
    late_continuous = serve_continuous(two(), slots=2)[1]
    assert late_static.start == pytest.approx(prefill_ms(64) + 99 * step_ms(1))
    assert late_continuous.start == pytest.approx(prefill_ms(64))


@pytest.mark.parametrize("serve", [serve_static, serve_continuous])
@pytest.mark.parametrize("slots", [1, 3, 8])
def test_every_request_is_served_once_and_slots_never_overlap(serve, slots):
    done = serve(make_requests(seed_everything(1), 60, per_second=3.0), slots)
    for slot in range(slots):
        turns = sorted((r for r in done if r.slot == slot), key=lambda r: r.start)
        assert all(a.end <= b.start for a, b in pairwise(turns))
    assert all(r.arrival <= r.start < r.first <= r.end for r in done)
    assert all(0 <= r.slot < slots for r in done)


def test_with_one_slot_the_two_policies_are_the_same():
    ends = [
        [r.end for r in serve(make_requests(seed_everything(0), 30, 2.0), 1)]
        for serve in (serve_static, serve_continuous)
    ]
    assert ends[0] == pytest.approx(ends[1])


def test_continuous_batching_wins_on_waiting_and_on_throughput():
    results = [
        summarize(serve(make_requests(seed_everything(0), 30, 2.0), 6), 6)
        for serve in (serve_static, serve_continuous)
    ]
    assert results[1]["first_median"] < results[0]["first_median"] / 10
    assert results[1]["tokens_per_second"] > 1.5 * results[0]["tokens_per_second"]


def test_waiting_explodes_near_full_capacity():
    # With 4 slots this server writes about 72 tokens/s, or about 1.4 answers a second.
    def median_wait(per_second):
        done = serve_continuous(make_requests(seed_everything(0), 3000, per_second), 4)
        return summarize(done, 4)["first_median"]

    assert median_wait(1.0) < 500 < 30_000 < median_wait(1.5)


def test_cost_by_hand():
    # Batch of 1: 1000 / 29.3 = 34.1 tokens/s = 122,867 tokens/hour. $0.20 / 0.122867 = $1.63.
    assert dollars_per_million(0.20, 1) == pytest.approx(1.63, abs=0.005)
    assert dollars_per_million(0.20, 1, busy=0.5) == pytest.approx(3.26, abs=0.01)


def test_time_stream_reads_the_first_token_and_the_pace():
    def chunk(text):
        return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text))])

    chunks = [chunk(""), chunk("Well"), chunk(" met"), chunk(".")]
    client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: iter(chunks)))
    )
    ticks = iter([0.0, 0.5, 0.6, 0.7])
    result = time_stream(client, "any", "Hello", clock=lambda: next(ticks))
    assert result["first_token"] == pytest.approx(0.5)
    assert result["latency"] == pytest.approx(0.7)
    assert result["pieces_per_second"] == pytest.approx(10.0)


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "serving.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    assert len(read_json(export.LESSON, "serving")["requests"]) == export.N_REQUESTS
