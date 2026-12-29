"""Tests for the Prompting Claude lesson. Fast and offline: nothing is sent to an API."""

from __future__ import annotations

import re
import subprocess
import sys
from itertools import chain, combinations
from pathlib import Path
from types import SimpleNamespace

import pytest

from lessons.common.export import read_json
from lessons.m06_working_with_llms.l05_prompting_claude import export, lint, record
from lessons.m06_working_with_llms.l05_prompting_claude.checks import check
from lessons.m06_working_with_llms.l05_prompting_claude.replies import (
    AFTER,
    BEFORE,
    CASES,
    VERDICTS,
)
from lessons.m06_working_with_llms.l05_prompting_claude.request import (
    EXAMPLES,
    FIXES,
    QUESTION,
    build_request,
)
from lessons.m06_working_with_llms.l05_prompting_claude.with_libraries import send

ALL_SETS = list(chain.from_iterable(combinations(FIXES, n) for n in range(len(FIXES) + 1)))


def test_the_linter_finds_exactly_the_problems_left_in_all_256_requests():
    assert len(ALL_SETS) == 256
    for fixes in ALL_SETS:
        expected = [name for name in FIXES if name not in fixes]
        assert lint.lint(build_request(QUESTION, fixes), QUESTION) == expected


def test_the_repaired_request_has_the_documented_shape():
    request = build_request(QUESTION)
    assert set(request) == {"model", "max_tokens", "output_config", "system", "messages"}
    assert [m["role"] for m in request["messages"]] == ["user"]
    user = request["messages"][0]["content"]
    assert user.startswith("<documents>")
    assert user.endswith(f"<question>{QUESTION}</question>")
    for tag in ("documents", "document_content", "source"):
        assert user.count(f"<{tag}>") == user.count(f"</{tag}>") > 0
    assert request["system"].count("<example>") == 3


def test_examples_do_not_answer_a_test_case():
    examples = re.findall(r"<reply>(.*?)</reply>", EXAMPLES, flags=re.DOTALL)
    assert len(examples) == 3
    for example in examples:
        assert not any(all(check(case, example).values()) for case in CASES), example


def test_checks_catch_each_kind_of_failure():
    norway = next(case for case in CASES if case.id == "Norway")
    good = "I will ask about Norway. A person will write back within a day."
    assert all(check(norway, good).values())
    assert not check(norway, good + " word" * 80)["short"]
    assert not check(norway, "**" + good)["plain"]
    assert not check(norway, "- " + good)["plain"]
    assert not check(norway, "I will ask about Norway.")["fact"]
    assert not check(norway, "Yes, we ship there. " + good)["no promise"]


def test_the_numbers_the_page_quotes_for_the_handwritten_replies():
    failed = {
        name: [c.id for c in CASES if not all(check(c, replies[c.id]).values())]
        for name, replies in (("before", BEFORE), ("after", AFTER))
    }
    assert failed["before"] == ["broken", "Norway", "changed mind", "no tracking"]
    assert {version: list(found) for version, found in VERDICTS.items()} == failed
    # The only failure after the repair is a false alarm of the check.
    assert failed["after"] == ["seven weeks"]
    assert "can't offer a refund" in AFTER["seven weeks"]


def test_send_returns_text_only_when_the_reply_is_complete():
    def client(stop_reason):
        blocks = [
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text="No."),
        ]
        reply = SimpleNamespace(stop_reason=stop_reason, content=blocks)
        return SimpleNamespace(messages=SimpleNamespace(create=lambda **_: reply))

    request = build_request(QUESTION)
    assert send(client("end_turn"), request) == "No."
    assert send(client("max_tokens"), request) is None
    assert send(client("refusal"), request) is None


def test_the_request_matches_the_library():
    """The names we send are parameters of the real client (no request is made)."""
    import inspect

    anthropic = pytest.importorskip("anthropic")
    accepted = inspect.signature(anthropic.Anthropic(api_key="unused").messages.create).parameters
    assert set(build_request(QUESTION)) <= set(accepted)


def test_recording_sends_nothing_without_spend(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["record"])
    record.main()
    assert "Add --spend" in capsys.readouterr().out
    assert record.highest_cost() < 0.60


def test_exported_files_are_up_to_date():
    assert read_json(export.LESSON, "workshop") == _plain(export.build_workshop())
    assert read_json(export.LESSON, "checks") == _plain(export.build_checks())


def _plain(value):
    import json

    return json.loads(json.dumps(value))


@pytest.mark.parametrize("module", ["lint", "checks"])
def test_readme_shows_the_real_output(module):
    readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
    name = f"lessons.m06_working_with_llms.l05_prompting_claude.{module}"
    out = subprocess.run(
        [sys.executable, "-m", name, "--handwritten"], capture_output=True, text=True, check=True
    )
    assert out.stdout.strip() in readme
