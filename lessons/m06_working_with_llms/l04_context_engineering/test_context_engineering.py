"""Tests for the context engineering lesson. Fast and offline: no model is loaded."""

from __future__ import annotations

import itertools
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from lessons.common.llm import ScriptedLLM, estimate_tokens
from lessons.m06_working_with_llms.l04_context_engineering.context import (
    CLEARED,
    KEEP_ROUNDS,
    RESERVE,
    WINDOW,
    Block,
    keep_everything,
    llm_summarizer,
    make_clear_tool_results,
    make_compact,
    replay,
    sliding_window,
    total,
)
from lessons.m06_working_with_llms.l04_context_engineering.conversation import EVENTS, FACTS
from lessons.m06_working_with_llms.l04_context_engineering.cost import (
    DEFAULT_PRICES,
    Prices,
    Usage,
    cost,
    shared_prefix_tokens,
    total_cost,
    usage_of,
)
from lessons.m06_working_with_llms.l04_context_engineering.demo import main as demo
from lessons.m06_working_with_llms.l04_context_engineering.recorded import (
    recorded_counter,
    recorded_summarizer,
)
from lessons.m06_working_with_llms.l04_context_engineering.with_libraries import (
    CLEAR_TOOL_RESULTS,
    COMPACT,
    MODEL,
    ask_managed,
    ask_with_cache,
    count_prompt_tokens,
    usage_of_response,
)


def words(text: str) -> int:
    """A token counter a person can check: one token per word."""
    return len(text.split())


def block(id: str, tokens: int, round: int, kind: str = "user") -> Block:
    return Block(id, kind, f"text of {id}", tokens, round)


HISTORY = [
    block("a", 100, 0),
    block("b", 300, 0, "tool_result"),
    block("c", 100, 1),
    block("d", 300, 1, "tool_result"),
    block("e", 100, 2),
]


def test_every_model_call_sends_the_whole_conversation_again():
    calls = replay(keep_everything, count=words)
    model_events = [i for i, e in enumerate(EVENTS) if e.kind in ("assistant", "tool_call")]
    assert [call.event for call in calls] == model_events
    # The prompt of each call is the pinned blocks plus every event before it.
    pinned = calls[0].prompt_tokens - sum(words(e.text) for e in EVENTS[: calls[0].event])
    for call in calls:
        assert call.prompt_tokens == pinned + sum(words(e.text) for e in EVENTS[: call.event])
    assert [c.prompt_tokens for c in calls] == sorted(c.prompt_tokens for c in calls)


def test_keep_everything_is_rejected_once_the_window_is_full():
    calls = replay(keep_everything, count=estimate_tokens)
    rejected = [not call.fits for call in calls]
    assert not rejected[0]
    assert rejected[-1]
    assert rejected == sorted(rejected)  # once it stops fitting, it never fits again
    for call in calls:
        assert call.fits == (call.prompt_tokens + RESERVE <= WINDOW)


def test_sliding_window_drops_whole_rounds_oldest_first():
    managed = sliding_window(HISTORY, 600, current_round=2)
    assert [b.id for b in managed.history] == ["c", "d", "e"]
    assert managed.note == "dropped 1 round(s)"
    assert sliding_window(HISTORY, 900, current_round=2).history == HISTORY  # it fits: untouched
    # The current round is never dropped, even when it alone is too large.
    assert [b.id for b in sliding_window(HISTORY, 50, current_round=2).history] == ["e"]


def test_clearing_tool_results_keeps_the_dialogue():
    clear = make_clear_tool_results(words)
    managed = clear(HISTORY, 700, current_round=2)
    assert [b.id for b in managed.history] == ["a", "b", "c", "d", "e"]
    assert managed.history[1].text == CLEARED
    assert managed.history[1].tokens == words(CLEARED)
    assert managed.history[3].text == "text of d"  # clearing stops as soon as it fits
    assert managed.note == "cleared 1 tool result(s)"


def test_compaction_replaces_old_rounds_with_a_summary():
    llm = ScriptedLLM(default="Customer has two open issues.")
    compact = make_compact(llm_summarizer(llm), words)
    managed = compact(HISTORY, 600, current_round=2)
    summary, *kept = managed.history
    assert summary.kind == "summary"
    assert summary.text == "Customer has two open issues."
    assert [b.id for b in kept] == ["c", "d", "e"]  # the last KEEP_ROUNDS rounds are untouched
    assert KEEP_ROUNDS == 2
    assert managed.summary_call == (words(llm.calls[0].messages[0].content), 5)
    assert "text of a" in llm.calls[0].messages[0].content  # the model saw what it summarizes
    assert compact(HISTORY, 900, current_round=2).history == HISTORY  # it fits: no call
    assert len(llm.calls) == 1


def test_managed_strategies_always_fit_the_window():
    llm = ScriptedLLM(default="A short summary.")
    for strategy in (
        sliding_window,
        make_clear_tool_results(estimate_tokens),
        make_compact(llm_summarizer(llm), estimate_tokens),
    ):
        calls = replay(strategy, count=estimate_tokens)
        assert all(call.fits for call in calls)
        assert len(calls) == 19


def test_facts_are_lost_when_their_text_leaves_the_context():
    calls = replay(sliding_window, count=estimate_tokens, window=1100, reserve=100)
    statuses = {status for call in calls for status in call.facts}
    assert statuses == {"unsaid", "kept", "lost"}
    assert calls[0].facts == ["unsaid"] * len(FACTS)
    assert any(call.blind for call in calls)  # an answer repeats something no longer there
    everything = replay(keep_everything, count=estimate_tokens)
    assert "lost" not in {status for call in everything for status in call.facts}
    assert not any(call.blind for call in everything)
    # The answer to "which day is the lamp coming" needs the day and the neighbor.
    reminder = next(call for call in everything if "If you are out" in EVENTS[call.event].text)
    assert reminder.needs == [True, True, False, False, False]


def test_shared_prefix_stops_at_the_first_changed_block():
    a, b, c = block("a", 10, 0), block("b", 20, 0), block("c", 30, 1)
    assert (
        shared_prefix_tokens([a, b, c], [a, b]) == 30
    )  # appended: all of the old prompt is reused
    assert shared_prefix_tokens([a, c], [a, b, c]) == 10  # b was removed: c no longer lines up
    assert shared_prefix_tokens([a, b], []) == 0


def test_cost_of_one_call_by_hand():
    prices = Prices(input=2.0, output=10.0, cache_write=2.5, cache_read=0.1)
    usage = Usage(prompt=1000, cached=800, output=100)
    # no cache: 1000 * 2 + 100 * 10 = 3000 millionths of a dollar
    assert cost(usage, prices, caching=False) == pytest.approx(3000e-6)
    # cache: 800 * 0.1 + 200 * 2.5 + 100 * 10 = 1580
    assert cost(usage, prices, caching=True) == pytest.approx(1580e-6)
    with_summary = Usage(prompt=1000, cached=800, output=100, summary_input=500, summary_output=50)
    assert cost(with_summary, prices, caching=True) == pytest.approx((1580 + 1000 + 500) * 1e-6)


def test_appending_keeps_the_cache_and_editing_breaks_it():
    appended = usage_of(replay(keep_everything, count=estimate_tokens, window=10**9))
    # Every call after the first finds the whole previous prompt in the cache.
    for before, after in itertools.pairwise(appended):
        assert after.cached == before.prompt
    slid_calls = replay(sliding_window, count=estimate_tokens)
    slid = usage_of(slid_calls)
    pinned = total(slid_calls[0].blocks[:2])
    drops = [i for i, call in enumerate(slid_calls) if call.note]
    assert drops
    assert all(slid[i].cached == pinned for i in drops)


class FakeEndpoint:
    """Stands in for ``client.messages``: remembers what it was asked."""

    def __init__(self, answer: object) -> None:
        self.answer = answer
        self.requests: list[dict] = []

    def create(self, **request: object) -> object:
        self.requests.append(request)
        return self.answer

    def count_tokens(self, **request: object) -> object:
        self.requests.append(request)
        return self.answer


def test_the_api_usage_maps_to_the_lessons_usage() -> None:
    response = SimpleNamespace(
        usage=SimpleNamespace(
            input_tokens=40,
            cache_read_input_tokens=1_200,
            cache_creation_input_tokens=300,
            output_tokens=25,
        )
    )
    usage = usage_of_response(response)
    assert usage == Usage(prompt=1_540, cached=1_200, output=25)
    # A response from a call without caching reports None for both cache fields.
    plain = SimpleNamespace(
        usage=SimpleNamespace(
            input_tokens=500,
            cache_read_input_tokens=None,
            cache_creation_input_tokens=None,
            output_tokens=10,
        )
    )
    assert usage_of_response(plain) == Usage(prompt=500, cached=0, output=10)


def test_the_library_calls_send_what_the_page_says() -> None:
    messages = [{"role": "user", "content": "Where is my order?"}]
    endpoint = FakeEndpoint(SimpleNamespace(input_tokens=12))
    client = SimpleNamespace(messages=endpoint, beta=SimpleNamespace(messages=endpoint))

    assert count_prompt_tokens(client, "Be brief.", messages) == 12
    ask_with_cache(client, "Be brief.", messages)
    ask_managed(client, messages, CLEAR_TOOL_RESULTS)
    ask_managed(client, messages, COMPACT)

    counted, cached, cleared, compacted = endpoint.requests
    assert counted == {"model": MODEL, "system": "Be brief.", "messages": messages}
    assert cached["cache_control"] == {"type": "ephemeral"}
    assert cleared["context_management"]["edits"][0]["type"].startswith("clear_tool_uses")
    assert compacted["betas"] == ["compact-2026-01-12"]


def test_the_readme_shows_the_real_output_of_the_demo(capsys: pytest.CaptureFixture[str]) -> None:
    demo()
    readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
    assert capsys.readouterr().out.strip() in readme


def test_details_outside_the_tracked_facts_are_lost_too():
    """The page says so: the recap at call 18 names the lamp, and clearing removed it."""
    count = recorded_counter()
    calls = replay(make_clear_tool_results(count), count=count)
    recap = calls[17]
    assert "brass desk lamp" in EVENTS[recap.event].text
    assert not any("brass desk lamp" in block.text for block in recap.blocks)
    assert not any(call.blind for call in calls)


def test_compaction_costs_more_because_of_the_summary_calls():
    count = recorded_counter()
    everything = replay(keep_everything, count=count, window=1_000_000)
    compacted = replay(make_compact(recorded_summarizer(), count), count=count)
    without = [replace(call, summary_call=None) for call in compacted]
    cents = [
        100 * total_cost(calls, DEFAULT_PRICES, caching=True)
        for calls in (everything, without, compacted)
    ]
    assert cents == pytest.approx([1.82, 1.75, 2.35], abs=0.005)
