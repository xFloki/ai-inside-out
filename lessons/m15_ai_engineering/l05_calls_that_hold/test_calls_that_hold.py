"""Tests for the lesson: the rules by hand, the numbers of the page, and what the real SDK does."""

from __future__ import annotations

import json
import random

import pytest

from lessons.m15_ai_engineering.l05_calls_that_hold import budget, storm, with_sdk
from lessons.m15_ai_engineering.l05_calls_that_hold.calls import (
    CallFailed,
    Reply,
    call,
    layers_of_retries,
    wait_before,
    worth_retrying,
)

OK = Reply(200, "hello")
BUSY = Reply(429)


class Clock:
    def __init__(self) -> None:
        self.now, self.waits = 0.0, []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)
        self.now += seconds


def scripted(*replies: Reply):
    left = list(replies)
    return lambda: left.pop(0)


def test_only_failures_that_can_pass_are_retried():
    assert [s for s in (400, 401, 403, 404, 413) if worth_retrying(Reply(s))] == []
    assert all(worth_retrying(Reply(s)) for s in (408, 409, 429, 500, 504, 529))
    assert not worth_retrying(Reply(429, code="enforced_spend_limit_reached"))


def test_a_call_waits_and_then_works():
    clock = Clock()
    assert call(scripted(BUSY, Reply(529), OK), clock=clock, rng=random.Random(0)) == OK
    assert len(clock.waits) == 2
    assert 0 <= clock.waits[0] <= 1
    assert 0 <= clock.waits[1] <= 2


def test_no_reply_in_time_is_tried_again():
    replies = [TimeoutError(), OK]

    def send():
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    assert call(send, clock=Clock()) == OK


def test_a_bad_request_is_sent_once():
    with pytest.raises(CallFailed) as failed:
        call(scripted(Reply(400), OK), clock=Clock())
    assert failed.value.tries == 1


def test_it_gives_up_after_the_tries_and_before_the_deadline():
    clock = Clock()
    with pytest.raises(CallFailed) as failed:
        call(lambda: BUSY, tries=3, clock=clock)
    assert failed.value.tries == 3
    assert len(clock.waits) == 2
    clock = Clock()
    with pytest.raises(CallFailed):
        call(lambda: Reply(429, retry_after=50), clock=clock)
    assert clock.now <= 60


def test_the_wait_respects_the_header_and_the_ceiling():
    rng = random.Random(0)
    assert all(7 <= wait_before(0, 7, rng) <= 8 for _ in range(100))
    assert max(wait_before(20, None, rng) for _ in range(1000)) <= 30


def test_retries_multiply_through_layers():
    assert layers_of_retries(tries=3, layers=1) == 3
    assert layers_of_retries(tries=3, layers=3) == 27


def test_the_bucket_by_hand():
    bucket = storm.Bucket(rate=2, size=4)
    assert [bucket.take(0) for _ in range(5)] == [True] * 4 + [False]
    assert [bucket.take(0.5), bucket.take(0.5)] == [True, False]
    assert [bucket.take(100) for _ in range(5)] == [True] * 4 + [False]  # never more than 4


def test_why_each_rule_fails():
    # After 1 s: every coin that falls is taken, the six tries are just over too soon.
    one, doubling = (
        storm.simulate(s) for s in storm.STRATEGIES if s.id in ("one_second", "doubling")
    )
    assert one.answered == int(storm.SIZE + storm.RATE * one.end)
    # Doubling: there was time for everybody, but the jar overflowed between two waves.
    assert storm.SIZE + storm.RATE * doubling.end > storm.REQUESTS
    assert doubling.answered < storm.REQUESTS


def test_the_storm_of_the_page():
    runs = {s.id: storm.simulate(s) for s in storm.STRATEGIES}
    assert {k: r.answered for k, r in runs.items()} == {
        "at_once": 5,
        "one_second": 15,
        "doubling": 22,
        "jitter": 37,
        "paced": 40,
    }
    assert runs["at_once"].sent == 220
    assert runs["paced"].sent == 40
    assert runs["paced"].end == 19.5
    assert all(r.answered + r.gave_up == storm.REQUESTS for r in runs.values())
    # Doubling without chance: everyone who was refused comes back in the same instant.
    assert len({at for at, *_ in runs["doubling"].events}) == storm.TRIES
    jitter = storm.STRATEGIES[3]
    assert storm.average(jitter)["answered"] == pytest.approx(37.3, abs=0.1)


def test_cost_and_budget_by_hand():
    # 1,000 tokens in at $4 and 100 out at $20 per million
    assert budget.cost(budget.OPUS, 1000, 100) == pytest.approx(0.004 + 0.002)
    purse = budget.Budget(cap=0.01)
    assert purse.allows(budget.OPUS, 1000, 300)  # 0.004 + 0.006 is the cap exactly
    assert not purse.allows(budget.OPUS, 1000, 400)
    purse.pay(budget.OPUS, 1000, 100)
    assert not purse.allows(budget.OPUS, 1000, 100)


@pytest.mark.parametrize("cents", range(1, 13))
def test_no_task_ever_passes_its_cap(cents):
    for task in budget.load_tasks():
        _, spent = budget.run_with_cap(task, cents / 100)
        assert spent <= cents / 100 + 1e-12


def test_the_cap_on_the_page():
    tasks = budget.load_tasks()
    assert sum(t.right for t in tasks) == 13
    assert sum(t.cost() for t in tasks) == pytest.approx(1.126, abs=0.001)
    dearest = sorted(tasks, key=lambda t: t.cost())[-4:]
    assert sum(t.right for t in dearest) == 1
    assert sum(t.cost() for t in dearest) / sum(t.cost() for t in tasks) == pytest.approx(
        0.33, abs=0.005
    )
    kept = {}
    for cents in (6, 7, 8, 10):
        runs = [(t, *budget.run_with_cap(t, cents / 100)) for t in tasks]
        kept[cents] = sum(t.right for t, made, _ in runs if made == len(t.calls))
    assert kept == {6: 10, 7: 10, 8: 12, 10: 13}


def test_a_loop_costs_with_the_square_of_its_length():
    # The dearest kind of recorded task: 500 tokens first, about 107 more in every call.
    calls = next(t for t in budget.load_tasks() if "four months late" in t.question).calls
    assert calls[0][0] == 500
    assert (calls[-1][0] - calls[0][0]) / 15 == pytest.approx(107, abs=1)
    assert budget.loop_cost(16, 500, 107) == pytest.approx(0.083, abs=0.001)
    assert budget.loop_cost(100, 500, 107) == pytest.approx(2.32, abs=0.01)


def test_the_night_bill():
    night = budget.Night()
    totals = [
        budget.night_bill(night, budget.OPUS, batch, cache)["total"]
        for batch in (False, True)
        for cache in (False, True)
    ]
    assert totals == pytest.approx([15.80, 4.41, 7.90, 2.21], abs=0.01)
    # Anthropic reports hit rates from 30% to 98% inside batches: the saving can almost vanish.
    few, many = (
        budget.night_bill(night, budget.OPUS, batch=True, cache=True, hits=hits)["total"]
        for hits in (0.30, 0.98)
    )
    assert (few, many) == pytest.approx((7.24, 2.34), abs=0.01)


# What the real SDK does, against a transport that never leaves this process.


def fake_client(monkeypatch, handler):
    anthropic = pytest.importorskip("anthropic")
    httpx = pytest.importorskip("httpx2")
    waits = []
    monkeypatch.setattr("time.sleep", waits.append)
    http = anthropic.DefaultHttpxClient(transport=httpx.MockTransport(handler))
    return anthropic.Anthropic(api_key="not-a-key", http_client=http), httpx, waits


MESSAGE = {
    "id": "msg_1",
    "type": "message",
    "role": "assistant",
    "model": "claude-opus-5-6",
    "content": [{"type": "text", "text": "hello"}],
    "stop_reason": "end_turn",
    "stop_sequence": None,
    "usage": {"input_tokens": 5, "output_tokens": 1},
}


def test_the_sdk_retries_and_obeys_the_header(monkeypatch):
    seen = []

    def handler(request):
        seen.append(request)
        if len(seen) == 1:
            return httpx.Response(429, headers={"retry-after": "7"}, json={})
        return httpx.Response(200, json=MESSAGE)

    client, httpx, waits = fake_client(monkeypatch, handler)
    assert with_sdk.ask(client, "hi").content[0].text == "hello"
    assert waits == [7.0]  # exactly what the header says: no chance added


def test_the_sdk_waits_for_a_timeout_three_times_by_default(monkeypatch):
    import anthropic

    sent = []

    def handler(request):
        sent.append(request)
        raise httpx.ReadTimeout("no answer", request=request)

    client, httpx, _ = fake_client(monkeypatch, handler)
    with pytest.raises(anthropic.APITimeoutError):
        client.messages.create(
            model="claude-opus-5-6", max_tokens=10, messages=[{"role": "user", "content": "hi"}]
        )
    assert len(sent) == 3
    assert client.timeout.read == 600  # so one call can take half an hour to fail


def test_a_batch_names_every_request(monkeypatch):
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "msgbatch_1", "type": "message_batch"})

    client, httpx, _ = fake_client(monkeypatch, handler)
    with_sdk.ask_tonight(client, {"mail-1": "hi", "mail-2": "bye"})
    assert [r["custom_id"] for r in sent[0]["requests"]] == ["mail-1", "mail-2"]


def test_export_is_reproducible():
    from lessons.m15_ai_engineering.l05_calls_that_hold import export

    assert export.build_storm() == export.build_storm()
    assert export.build_tasks() == export.build_tasks()
