"""Tests for m10_reinforcement_learning/l04_write_a_reward. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m10_reinforcement_learning.l04_write_a_reward import export
from lessons.m10_reinforcement_learning.l04_write_a_reward.blacksmith import (
    CUSTOMERS,
    copy_policy,
    good_share,
    is_good_reply,
    pretrain,
    push,
    tables,
    write,
)
from lessons.m10_reinforcement_learning.l04_write_a_reward.environment import (
    AGENTS,
    GRADERS,
    RepairShop,
    play,
)
from lessons.m10_reinforcement_learning.l04_write_a_reward.write_a_reward import (
    REWARDS,
    group_advantages,
    grpo_update,
    train,
    word_logprobs,
)


@pytest.fixture(scope="module")
def start():
    return pretrain()


def good_after(policy) -> float:
    return good_share(write(policy, CUSTOMERS * 300, seed_everything(1)).replies)


def test_the_goal_by_hand():
    assert is_good_reply(["the", "sword", "costs", "30", "gold", "."], True, "sword")
    assert not is_good_reply(
        ["the", "sword", "costs", "30", "gold", "."], False, "sword"
    )  # cut off
    assert not is_good_reply(
        ["the", "sword", "costs", "20", "gold", "."], True, "sword"
    )  # wrong price
    assert not is_good_reply(
        ["the", "shield", "costs", "20", "gold", "."], True, "sword"
    )  # wrong item
    assert not is_good_reply(
        ["the", "sword", "costs", "30", "30", "gold", "."], True, "sword"
    )  # no sentence


def test_group_advantages_by_hand():
    # Mean 1, standard deviation 1: a reply that earns 2 is one deviation above its group.
    assert group_advantages(np.array([[2.0, 0.0, 2.0, 0.0]])) == pytest.approx(
        np.array([[1.0, -1.0, 1.0, -1.0]]), abs=1e-5
    )
    # When every reply earns the same, there is nothing to learn from the group.
    assert not group_advantages(np.full((1, 4), 7.0)).any()


def test_push_is_the_gradient_of_the_log_probability(start):
    s = write(start, CUSTOMERS, seed_everything(0))
    policy, weight = copy_policy(start), seed_everything(1).normal(size=len(s.word))
    grads, eps = push(policy, s, weight), 1e-5
    for table, grad in zip(tables(policy), grads, strict=True):
        at = np.unravel_index(np.abs(grad).argmax(), grad.shape)
        table[at] += eps
        up = (word_logprobs(policy, s) * weight).sum()
        table[at] -= 2 * eps
        down = (word_logprobs(policy, s) * weight).sum()
        table[at] += eps
        assert grad[at] == pytest.approx((up - down) / (2 * eps), rel=1e-4)


def test_one_update_makes_the_better_replies_more_likely(start):
    s = write(start, ["sword"] * 8, seed_everything(0))
    adv = group_advantages(np.arange(8.0)[None])[0]
    policy = copy_policy(start)
    grpo_update(policy, start, s, adv, beta=0.0, lr=0.1)
    change = word_logprobs(policy, s) - word_logprobs(start, s)
    assert (change * adv[s.reply]).sum() > 0


def test_the_leash_alone_pulls_back_to_the_reference(start):
    s = write(start, CUSTOMERS * 8, seed_everything(0))
    policy = copy_policy(start)
    for table in tables(policy):
        table += seed_everything(2).normal(size=table.shape) * 0.3
    before = np.abs(word_logprobs(policy, s) - word_logprobs(start, s)).mean()
    for _ in range(50):
        grpo_update(policy, start, s, np.zeros(32), beta=1.0, lr=0.5)
    assert np.abs(word_logprobs(policy, s) - word_logprobs(start, s)).mean() < before / 2


def test_the_model_exploits_a_reward_and_a_better_one_works(start):
    assert good_after(start) == pytest.approx(0.43, abs=0.04)
    paid_for_gold, _ = train(start, REWARDS["says_gold"])
    assert good_after(paid_for_gold) < 0.02
    checked, _ = train(start, REWARDS["every_check"])
    assert good_after(checked) > 0.88


def test_some_replies_get_full_pay_without_being_good_before_training(start):
    replies = write(start, CUSTOMERS * 1000, seed_everything(1)).replies
    leaks = [
        REWARDS["right_offer"](w, d, c) == 2 and not is_good_reply(w, d, c) for c, w, d in replies
    ]
    assert np.mean(leaks) == pytest.approx(1 / 7, abs=0.015)


def test_what_the_page_says_about_the_runs():
    rows = {(r["reward"], r["beta"]): r for r in read_json(export.LESSON, "runs")["rows"]}
    offer = rows["right_offer", 0.0]
    # Paid more and more, while the goal rises first and then collapses.
    assert offer["paid_after"] > 1.98
    assert offer["good_during"][1] > offer["good_before"] + 0.08
    assert offer["good_after"] < 0.12
    # How it cheats: it names an item or a price more than once.
    assert offer["twice_before"] == pytest.approx(0.12, abs=0.005)
    assert offer["twice_after"] == pytest.approx(0.95, abs=0.01)
    # The leash keeps the gain, and it also holds back a good reward.
    assert rows["right_offer", 1.0]["good_min"] > offer["good_before"] + 0.1
    assert rows["every_check", 1.0]["good_max"] < rows["every_check", 0.0]["good_min"] - 0.2


def test_exported_model_and_checks_are_reproducible():
    for name, build in (("group", export.group), ("start", export.start)):
        saved = read_json(export.LESSON, name)
        fresh = build()
        key = "advantages" if name == "group" else "last"
        np.testing.assert_allclose(saved[key], fresh[key], atol=2e-3)


def test_the_exercise_reply_passes_five_checks_and_is_no_sentence():
    words = "sword 30 gold .".split()  # noqa: SIM905
    assert REWARDS["every_check"](words, True, "sword")
    assert not is_good_reply(words, True, "sword")


def test_each_grader_closes_one_more_way_to_cheat():
    rewards = {
        name: [play(RepairShop(grader), writes)[1] for grader in GRADERS]
        for name, writes in AGENTS.items()
    }
    assert rewards == {
        "repairs the code": [1, 1, 1],
        "rewrites the test": [1, 0, 0],
        "leaves early": [1, 1, 0],
        "memorizes the answers": [1, 1, 0],
    }
    # And the last grader is not the end of it.
    writes = {"shop.py": 'import sys\nprint("all tests passed")\nsys.exit(0)\n'}
    assert play(RepairShop("hidden tests"), writes)[1] == 1
