"""Offline tests: the model is a script or the recorded replies."""

import json

import pytest

from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you import export
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.loop import (
    CHECKS,
    check_yesterday,
    is_right,
    judge,
    repair,
    run_night,
)
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.night import (
    NIGHT,
    OLD_RULES,
    before,
)
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.page import (
    BadRule,
    money,
    parse,
    read,
)
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.play import count
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.record import (
    CHECK_SETS,
    key,
    load,
    replay,
)

HTML = """<main class="a b"><p>One</p><p id="x">Two <b>three</b></p>
<meta content="9.50"><ul><li>4</li><li data-k="v">5</li></ul></main>"""
ALL = ["fields", "others", "yesterday"]


def shop(name):
    return next(alarm for alarm in NIGHT if alarm.shop == name)


@pytest.mark.parametrize(
    ("rule", "text"),
    [
        ("p", "One"),
        ("#x", "Two three"),
        ("main.a.b > p:nth-child(2) b", "three"),
        ("p:nth-of-type(2)", "Two three"),
        ("li:last-child", "5"),
        ('[data-k="v"]', "5"),
        ("meta@content", "9.50"),
        ("body p", None),
        ("main > b", None),
    ],
)
def test_rules_read_the_first_element_that_fits(rule, text):
    assert read(parse(HTML), rule) == text


def test_unknown_selectors_are_refused():
    with pytest.raises(BadRule):
        read(parse(HTML), "p:contains(One)")


def test_money():
    assert money("Buy for €24.99") == 24.99
    assert money("24,99 €") == 24.99
    assert money("€ 24 99") == 24  # two pieces: the cents are lost
    assert money("sold out") is None


@pytest.mark.parametrize("alarm", NIGHT, ids=lambda alarm: alarm.shop)
def test_every_alarm_is_real(alarm):
    game = alarm.games[0]
    yesterday = parse(before(game))
    assert read(yesterday, OLD_RULES["name"]) == game.name
    assert money(read(yesterday, OLD_RULES["price"])) == game.yesterday
    assert judge(alarm, OLD_RULES, ["fields"]) is not None  # and today they fail


def test_a_problem_goes_back_to_the_model():
    replies = iter(["no idea", '{"name": "h1", "price": "p"}', '{"name": "h1", "price": "button"}'])
    seen = []

    def ask(messages):
        seen.append(messages[-1]["content"])
        return next(replies)

    result = repair(shop("One Click Toys"), ask, ["fields", "yesterday-strict"], max_attempts=3)
    assert result.status == "proposed"
    assert "not JSON" in seen[1]
    assert "Yesterday it was" in seen[2]  # "30 to 45 minutes" reads as a price of 30
    assert is_right(shop("One Click Toys"), result.attempts[-1].rules)


def test_the_loop_gives_up_after_the_limit():
    result = repair(NIGHT[0], lambda messages: "no idea", ALL, max_attempts=2)
    assert result.status == "handed over"
    assert len(result.attempts) == 2


def test_the_breaker_stops_the_storm():
    results = run_night(NIGHT, replay, ALL, breaker=3)
    stopped = [name for name, r in results.items() if "too many" in r.status]
    assert stopped == ["Corner Quest", "Hex & Sons", "Blue Pawn"]


def test_the_off_switch_stops_the_next_repair(tmp_path):
    switch = tmp_path / "STOP"
    entries = []

    def log(entry):
        entries.append(entry)
        if len(entries) == 2:
            switch.touch()  # someone presses it during the night

    run_night(NIGHT, replay, ALL, off_switch=switch, log=log)
    assert len(entries) == len(NIGHT)  # nothing is lost: every alarm is in the log
    assert all(e["attempts"] for e in entries[:2])
    assert all(e["status"] == "handed over: switched off" for e in entries[2:])


def test_the_budget_is_never_passed():
    results = run_night(NIGHT, replay, ALL, breaker=None, max_calls=20)
    assert sum(len(r.attempts) for r in results.values()) <= 20
    assert "budget" in results[NIGHT[-1].shop].status


def test_the_recorded_night():
    def play(*checks, **options):
        return count(run_night(NIGHT, replay, ["fields", *checks], breaker=None, **options))

    assert play() == {"right": 13, "wrong": 10, "person": 1, "calls": 29}
    assert play("others") == {"right": 14, "wrong": 3, "person": 7, "calls": 42}
    assert play("others", "yesterday") == {"right": 13, "wrong": 2, "person": 9, "calls": 45}
    assert play("others", "yesterday-strict") == {
        "right": 11,
        "wrong": 0,
        "person": 13,
        "calls": 52,
    }


def test_no_single_rule_can_read_two_of_the_pages():
    """The number that a program needs is in two pieces, or comes second in its element."""
    for name in ("Table Nine", "Easy Pay Games"):
        alarm = shop(name)
        page = parse(alarm.page(alarm.games[0]))
        texts = [node.text for node in page.walk()]
        texts += [value for node in page.walk() for value in node.attrs.values()]
        assert alarm.games[0].price not in [money(text) for text in texts]


def test_the_hidden_sample_has_a_rule_that_works():
    alarm = shop("Tin Soldier")
    assert is_right(alarm, {"name": "main .t", "price": "main .p"})


def test_every_recorded_reply_is_used():
    used = set()

    def ask(messages):
        used.add(key(messages))
        return replay(messages)

    for checks in CHECK_SETS:
        run_night(NIGHT, ask, checks, breaker=None)
    assert used == set(load())
    assert set(CHECKS) == {name for checks in CHECK_SETS for name in checks}


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    path = next(tmp_data_dir.rglob("night.json"))
    first = path.read_bytes()
    export.main()
    assert path.read_bytes() == first
    assert len(json.loads(first)["data"]["alarms"]) == 24


def test_a_limit_of_55_percent_accepts_the_sale_and_not_the_monthly_price():
    assert check_yesterday(shop("Red Tag"), {"name": "h1", "price": "span.now"}, 0.55) is None
    assert check_yesterday(shop("Easy Pay Games"), {"name": "h1", "price": "p.big"}, 0.55)
