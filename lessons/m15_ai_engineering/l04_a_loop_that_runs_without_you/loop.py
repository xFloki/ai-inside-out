"""The loop: an alarm comes in, a model proposes a repair, checks judge it, a person decides.

``play.py`` runs it on the recorded night.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from functools import partial
from pathlib import Path

from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.night import (
    OLD_RULES,
    Alarm,
)
from lessons.m15_ai_engineering.l04_a_loop_that_runs_without_you.page import (
    BadRule,
    money,
    parse,
    read,
)

Ask = Callable[[list[dict]], str]  # messages in, the model's text out

PROMPT = """A program reads product pages of an online shop with two rules, one for the name of the \
product and one for its price. The shop changed its page and the rules no longer work.

A rule is a CSS selector. The first element that fits is read. Add @attribute to read an attribute \
in place of the text, as in img.cover@alt. You can use tags, .class, #id, [attribute="value"], \
spaces, >, :first-child, :last-child, :nth-child(n) and :nth-of-type(n).

The rules must work for every product of the shop. The price is what any customer pays for the \
product today.

Old rules: {rules}
Yesterday this page said: name "{name}", price {price:.2f}

The page today:
{page}

Reply only with JSON: {{"name": "<rule>", "price": "<rule>"}}"""


# region: checks
def extract(rules: dict, html: str) -> dict:
    page = parse(html)
    return {"name": read(page, rules["name"]), "price": money(read(page, rules["price"]))}


def check_fields(alarm: Alarm, rules: dict) -> str | None:
    """Do the rules find a name and a price?"""
    found = extract(rules, alarm.page(alarm.games[0]))
    if not found["name"]:
        return "The name rule finds nothing on the page."
    if not found["price"]:
        return "The price rule finds no price on the page."
    return None


def check_others(alarm: Alarm, rules: dict) -> str | None:
    """Do they also work on two more pages of the same shop?"""
    names = {extract(rules, alarm.page(alarm.games[0]))["name"]}
    for game in alarm.games[1:]:
        found = extract(rules, alarm.page(game))
        if not found["name"] or not found["price"]:
            return "The rules find nothing on another product page of this shop."
        names.add(found["name"])
    if len(names) < len(alarm.games):
        return "The name rule gives the same name for different products."
    return None


def check_yesterday(alarm: Alarm, rules: dict, limit: float = 0.3) -> str | None:
    """Is the name the same as yesterday, and the price within ``limit`` of it?"""
    game = alarm.games[0]
    found = extract(rules, alarm.page(game))
    if found["name"].lower() != game.name.lower():
        return f'The name is now "{found["name"]}". Yesterday it was "{game.name}".'
    if abs(found["price"] / game.yesterday - 1) > limit:
        return f"The price is now {found['price']:.2f}. Yesterday it was {game.yesterday:.2f}."
    return None


# endregion

CHECKS = {
    "fields": check_fields,
    "others": check_others,
    "yesterday": check_yesterday,
    "yesterday-strict": partial(check_yesterday, limit=0.02),
}


@dataclass
class Attempt:
    reply: str
    rules: dict | None
    problem: str | None  # what the first failed check said, or None if all passed


@dataclass
class Result:
    status: str  # "proposed" or "handed over"
    attempts: list[Attempt] = field(default_factory=list)


def read_reply(reply: str) -> dict | None:
    start, end = reply.find("{"), reply.rfind("}")
    try:
        rules = json.loads(reply[start : end + 1])
        return {"name": rules["name"].strip(), "price": rules["price"].strip()}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def first_message(alarm: Alarm) -> str:
    game = alarm.games[0]
    return PROMPT.format(
        rules=json.dumps(OLD_RULES), name=game.name, price=game.yesterday, page=alarm.page(game)
    )


# region: repair
def repair(alarm: Alarm, ask: Ask, checks: list[str], max_attempts: int) -> Result:
    messages = [{"role": "user", "content": first_message(alarm)}]
    result = Result("handed over")
    while len(result.attempts) < max_attempts:
        reply = ask(messages)
        rules = read_reply(reply)
        problem = judge(alarm, rules, checks)
        result.attempts.append(Attempt(reply, rules, problem))
        if problem is None:
            result.status = "proposed"  # a person still has to accept it
            break
        messages += [
            {"role": "assistant", "content": reply},
            {"role": "user", "content": f"{problem} Try again. Reply only with JSON."},
        ]
    return result


def judge(alarm: Alarm, rules: dict | None, checks: list[str]) -> str | None:
    """What the first failed check says, or None if all of them pass."""
    if rules is None:
        return "The reply is not JSON with a name rule and a price rule."
    try:
        return next((p for name in checks if (p := CHECKS[name](alarm, rules))), None)
    except BadRule as error:
        return f"A rule does not work: {error}."


# endregion


def is_right(alarm: Alarm, rules: dict) -> bool:
    """What the loop cannot know: are name and price right on all three pages?"""
    try:
        found = [extract(rules, alarm.page(game)) for game in alarm.games]
    except BadRule:
        return False
    return alarm.kind != "outage" and all(
        f["name"] == game.name and f["price"] == game.price
        for f, game in zip(found, alarm.games, strict=True)
    )


def minutes(time: str) -> int:
    hours, mins = map(int, time.split(":"))
    return (hours + 12) % 24 * 60 + mins  # noon is 0, so a night never wraps around


# region: night
def recent(alarms: tuple[Alarm, ...], i: int) -> int:
    """How many alarms came in the ten minutes up to alarm ``i``, this one included."""
    now = minutes(alarms[i].time)
    return sum(now - minutes(alarm.time) <= 10 for alarm in alarms[: i + 1])


def run_night(
    alarms: tuple[Alarm, ...],
    ask: Ask,
    checks: list[str],
    max_attempts: int = 3,
    breaker: int | None = 3,
    max_calls: int = 100,
    off_switch: Path | None = None,
    log: Callable[[dict], None] = lambda entry: None,
) -> dict[str, Result]:
    """Handle the alarms in order. ``breaker`` is how many may come within 10 minutes."""
    results = {}
    calls = 0
    for i, alarm in enumerate(alarms):
        if off_switch and off_switch.exists():
            result = Result("handed over: switched off")
        elif calls + max_attempts > max_calls:
            result = Result("handed over: the night's budget is spent")
        elif breaker and recent(alarms, i) > breaker:
            result = Result("handed over: too many alarms at once")
        else:
            result = repair(alarm, ask, checks, max_attempts)
        calls += len(result.attempts)
        results[alarm.shop] = result
        log({"time": alarm.time, "shop": alarm.shop, **asdict(result)})
    return results


# endregion
