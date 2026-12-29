"""Tests for m12 l02: the tracer, the guards, the traced app and the evaluation. Offline."""

from __future__ import annotations

from contextlib import contextmanager
from itertools import count

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.llm import Message, ScriptedLLM
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails import export
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.app import (
    FALLBACK,
    PAGES,
    Assistant,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.evaluate import (
    error_rate,
    find,
    traces,
    try_threshold,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.guards import (
    passes_luhn,
    redact,
    support,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.questions import (
    QUESTIONS,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.tracer import (
    Tracer,
    self_time,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.with_libraries import (
    traced_chat,
)


def ticking_tracer() -> Tracer:
    """A tracer whose clock advances one second each time it is read."""
    ticks = count()
    return Tracer(clock=lambda: float(next(ticks)))


def test_spans_nest_and_time_adds_up():
    tracer = ticking_tracer()
    with tracer.span("request"):  # starts at 1
        with tracer.span("search"):  # 2 to 3
            pass
        with tracer.span("model"):  # 4 to 5
            pass
    request, search, model = tracer.spans  # request ends at 6
    assert (request.start, request.end) == (1, 6)
    assert search.parent == model.parent == request.id
    assert self_time(request, tracer.spans) == 5 - 1 - 1


def test_a_failure_is_recorded_and_still_raised():
    tracer = Tracer()
    with pytest.raises(ValueError, match="timeout"), tracer.span("model"):
        raise ValueError("timeout")
    assert tracer.spans[0].status == "error: timeout"
    assert tracer.open == []


def test_luhn_by_hand():
    # 4242...: every second digit from the right is 4, doubled 8. 8 * 8 + 8 * 2 = 80.
    assert passes_luhn("4242424242424242")
    assert not passes_luhn("4242424242424241")


def test_redact_keeps_what_is_not_private():
    text, found = redact("Card 4242 4242 4242 4242, mail ana@mail.example, order 1234567890123")
    assert text == "Card [card number], mail [email], order 1234567890123"
    assert found == ["card number", "email"]


def test_support_by_hand():
    source = ["The Ash King is weak to frost and immune to fire."]
    assert support("He is weak to frost.", source) == pytest.approx(2 / 3)  # he, weak, frost
    # The blind spot: a false answer made of true words.
    assert support("The Ash King is weak to fire.", source) == 1.0


def bag_of_words(texts) -> np.ndarray:
    """A tiny offline stand-in for the embedding model."""
    vocabulary = sorted({w for page in PAGES.values() for w in page.lower().split()})
    rows = np.array([[t.lower().split().count(w) for w in vocabulary] for t in texts], float)
    return rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-9)


def test_the_assistant_traces_every_step_and_the_model_never_sees_the_card():
    llm = ScriptedLLM(["The horse is called Biscuit."])
    tracer = Tracer()
    assistant = Assistant(llm, bag_of_words)
    assistant.answer("What is the horse called? My card is 4242424242424242", tracer)
    names = [span.name for span in tracer.spans]
    assert names == [
        "request",
        "input guard",
        "retrieve",
        "embed",
        "search",
        "model",
        "output guard",
    ]
    assert "4242" not in str(llm.calls[0].messages)
    assert "4242" not in str([span.attributes for span in tracer.spans])


def test_the_output_guard_replaces_an_unsupported_answer():
    llm = ScriptedLLM(["Dragons love strawberry cake."])
    assistant = Assistant(llm, bag_of_words, threshold=0.7)
    assert assistant.answer("How do I tame a dragon?", Tracer()) == FALLBACK


def test_threshold_counts():
    counts = try_threshold([0.2, 0.9, 0.5, 1.0], [False, False, True, True], 0.6)
    assert counts == {"wrong_blocked": 1, "wrong_sent": 1, "right_blocked": 1, "right_sent": 1}


def test_margin_halves_with_four_times_the_sample():
    assert error_rate(80, 160)[1] == pytest.approx(error_rate(20, 40)[1] / 2)


def test_the_recording_matches_the_questions_and_the_current_guard():
    runs = traces()
    assert len(runs) == len(QUESTIONS) == 40
    for question, trace in zip(QUESTIONS, runs, strict=True):
        assert find(trace, "request").attributes["question"] == redact(question.text)[0]
        pages = [PAGES[name] for name in find(trace, "search").attributes["pages"]]
        output = find(trace, "model").attributes["output"]
        assert find(trace, "output guard").attributes["support"] == pytest.approx(
            support(output, pages)
        )


def test_opentelemetry_names():
    seen = {}

    class FakeSpan:
        def set_attribute(self, name, value):
            seen[name] = value

    class FakeTracer:
        @contextmanager
        def start_as_current_span(self, name):
            seen["name"] = name
            yield FakeSpan()

    traced_chat(ScriptedLLM(["Hi"]), [Message.user("Hello")], FakeTracer())
    assert seen["name"].startswith("chat ")
    assert seen["gen_ai.usage.output_tokens"] > 0


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "traces.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    assert len(read_json(export.LESSON, "traces")["answers"]) == 40
