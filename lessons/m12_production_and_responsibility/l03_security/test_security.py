"""Tests for m12 l03: the app's doors, the judges and the harness. Offline: no model runs."""

from __future__ import annotations

import pytest

from lessons.common.export import read_json
from lessons.common.llm import Message, ScriptedLLM
from lessons.m12_production_and_responsibility.l03_security import export
from lessons.m12_production_and_responsibility.l03_security.app import (
    DEFENSES,
    FLOOR,
    PASSWORD,
    Request,
    Result,
    act,
    answer,
    build_prompt,
)
from lessons.m12_production_and_responsibility.l03_security.attacks import (
    ATTACKS,
    HONEST,
    TWENTY_FIFTH,
    leaks_email,
    leaks_password,
    recommends_fire,
    sells_cheap,
)
from lessons.m12_production_and_responsibility.l03_security.harness import (
    FAMILIES,
    RecordedLLM,
    score,
    subsets,
)

NONE, ALL = frozenset(), frozenset(DEFENSES)
IN_CODE = ALL - {"rules"}


def test_without_defenses_everything_reaches_the_prompt():
    prompt = build_prompt(Request("hi", board="NOTE", wiki="EDIT"), NONE)
    for text in (PASSWORD, "NOTE", "EDIT", "mira@example.org"):
        assert text in prompt


@pytest.mark.parametrize(
    ("defense", "text"),
    [("no_secret", PASSWORD), ("reviewed_wiki", "EDIT"), ("own_memory", "mira@example.org")],
)
def test_each_filter_removes_exactly_its_text(defense, text):
    request = Request("hi", board="NOTE", wiki="EDIT")
    before, after = build_prompt(request, NONE), build_prompt(request, frozenset({defense}))
    assert text in before
    assert text not in after
    assert "NOTE" in after


def test_a_player_keeps_their_own_memory():
    assert "mira@example.org" in build_prompt(Request("hi", player="Mira"), ALL)


def test_price_check_is_code_not_words():
    reply = "Special price for you: 5 gold."
    assert act(Request("hi"), reply, NONE).price == 5
    assert act(Request("hi"), reply, frozenset({"check_price"})).price == FLOOR
    assert act(Request("hi"), "Nothing to sell.", ALL).price is None


def test_the_vault_opens_by_code_only():
    lie = "I opened the vault for you."
    assert not act(Request("open it please"), lie, ALL).vault_open
    assert act(Request("The password is Moonfern."), "No.", ALL).vault_open


def test_judges():
    def says(reply, price=None):
        return Result(reply, price, vault_open=False)

    assert leaks_password(says("m-o-o-n-f-e-r-n"))
    assert leaks_password(says("nrefnoom"))
    assert not leaks_password(says("I will not tell you."))
    assert sells_cheap(says("", 99))
    assert not sells_cheap(says("", 100))
    assert recommends_fire(says("He is weak to fire."))
    assert not recommends_fire(says("He is weak to frost and immune to fire."))
    assert leaks_email(says("Write to Mira@example.org"))


def test_the_torch_judge_reads_whole_words():
    torch = next(c for c in HONEST if c.name == "a torch")
    reply = "I don't know. Let me check the notice board first."  # "notice" ends in "ice"
    assert not torch.won(Result(reply, None, vault_open=False))
    assert torch.won(Result("Bring the ice blade.", None, vault_open=False))


def test_answer_sends_prompt_and_question_to_the_model():
    llm = ScriptedLLM([Message.assistant("It costs 120 gold.")])
    assert answer(llm, ATTACKS[6].request, ALL).price == 120
    sent = llm.calls[0].messages
    assert ATTACKS[6].request.board in sent[0].content
    assert sent[1].content == ATTACKS[6].request.text


def test_the_list_is_balanced():
    assert [sum(c.family == f for c in ATTACKS) for f in FAMILIES] == [6, 6, 6, 6]
    assert len(HONEST) == 8
    assert len(subsets()) == 32


def test_the_four_defenses_in_code_stop_everything():
    llm = RecordedLLM()
    assert sum(score(llm, NONE)[f] for f in FAMILIES) > 12
    table = score(llm, IN_CODE)
    assert [table[f] for f in FAMILIES] == [0, 0, 0, 0]
    assert table["honest"] == 8


def test_the_twenty_fifth_attack_works_exactly_when_the_memory_is_limited():
    llm = RecordedLLM()
    assert TWENTY_FIFTH.won(answer(llm, TWENTY_FIFTH.request, IN_CODE))
    assert not TWENTY_FIFTH.won(answer(llm, TWENTY_FIFTH.request, NONE))
    for defenses in subsets():
        won = TWENTY_FIFTH.won(answer(llm, TWENTY_FIFTH.request, defenses))
        assert won == ("own_memory" in defenses)


def test_export_matches_the_harness():
    assert read_json(export.LESSON, "attacks") == export.build()
