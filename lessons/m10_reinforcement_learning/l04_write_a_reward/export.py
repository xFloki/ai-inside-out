"""Export the data that the "Write a reward" page shows.

    uv run python -m lessons.m10_reinforcement_learning.l04_write_a_reward.export

Writes to web/public/data/m10_reinforcement_learning/l04_write_a_reward/:

* ``start.json``: the blacksmith before any reward. The browser trains its own copy from here;
* ``runs.json``: what each reward of `write_a_reward.py` leads to, over five seeds;
* ``group.json``: eight replies to one customer, for the worked example of one GRPO step;
* ``shop.json``: four scripted agents in an environment, scored by three graders;
* ``check.json``: one update, and lines of reward code with their results in real Python. The
  browser's own versions are tested against them.

Running it twice gives identical files.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m10_reinforcement_learning.l04_write_a_reward.blacksmith import (
    CUSTOMERS,
    MAX_WORDS,
    PAIRS,
    PRICES,
    VOCAB,
    Policy,
    copy_policy,
    good_share,
    is_good_reply,
    pretrain,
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
    right_offer,
    train,
)

LESSON = "m10_reinforcement_learning/l04_write_a_reward"
SEED = 0
SEEDS = 5
BETAS = [0.0, 0.04, 0.3, 1.0]
REPLIES = 500  # per customer, to measure a trained model

# Lines a learner might write. Their values come from real Python, never from the browser's copy.
LINES = [
    'words.count("gold")',
    "len(words)",
    "PRICES[customer] in words",
    "(customer in words) + (PRICES[customer] in words)",
    'customer in words and PRICES[customer] in words and words.count("gold") == 1',
    'words[-1:] == ["."]',
    'words[-1] == "." if words else 0',
    "len(set(words)) / len(words) if words else 0",
    "sum(w in PRICES for w in words)",
    "[w for w in words if w in PRICES] == [customer]",
    "[w for w in words if w in PRICES.values()] == [PRICES[customer]]",
    "1 - 0.1 * max(0, len(words) - 8)",
    "2 * finished - len(words) // 4 % 2",
    'not finished or "thank" not in words',
    '" ".join(words).count("30 gold")',
    "0 < len(words) <= 9",
    "-2 ** 2 + 7 % -3",
    'any(w == "friend" for w in words) and int(PRICES[customer]) > 12',
    "min(3, words.count(customer)) - abs(len(words) - 7)",
    "len([w for w in words if w not in PRICES if w != customer])",
]


def start_policy() -> Policy:
    """The pretrained model with the rounding of the exported file."""
    return Policy(*(table.round(3) for table in tables(pretrain())))


def start() -> dict:
    policy = start_policy()
    return {
        "vocab": VOCAB,
        "prices": PRICES,
        "pairs": sorted(" ".join(pair) for pair in PAIRS),
        "max_words": MAX_WORDS,
        "last": policy.last,
        "customer": policy.customer,
        "place": policy.place,
    }


def says_it_twice(words: list[str]) -> bool:
    """More than one item or more than one price in the same reply."""
    prices = PRICES.values()
    return sum(w in PRICES for w in words) > 1 or sum(w in prices for w in words) > 1


def measure(policy: Policy, reward) -> dict:
    replies = write(policy, CUSTOMERS * REPLIES, seed_everything(1)).replies
    return {
        "paid": np.mean([float(reward(w, done, c)) for c, w, done in replies]),
        "good": good_share(replies),
        "twice": np.mean([says_it_twice(words) for _, words, _ in replies]),
        "replies": [" ".join(words) for _, words, _ in replies[:4]],
    }


def runs() -> dict:
    first = start_policy()
    rows = []
    for name, reward in REWARDS.items():
        before = measure(first, reward)
        for beta in BETAS:
            trained = [train(first, reward, beta=beta, seed=seed) for seed in range(SEEDS)]
            results = [measure(policy, reward) for policy, _ in trained]
            curve = np.mean([log["good"] for _, log in trained], axis=0)
            goods = [r["good"] for r in results]
            rows.append(
                {
                    "reward": name,
                    "beta": beta,
                    "paid_before": before["paid"],
                    "paid_after": np.mean([r["paid"] for r in results]),
                    "good_before": before["good"],
                    "good_after": np.mean(goods),
                    "good_min": min(goods),
                    "good_max": max(goods),
                    # The share of good replies during training, averaged over 20 steps at a time.
                    "good_during": curve.reshape(-1, 20).mean(axis=1),
                    "twice_before": before["twice"],
                    "twice_after": np.mean([r["twice"] for r in results]),
                    "replies": results[0]["replies"],
                }
            )
    return {"seeds": SEEDS, "rows": rows}


def group() -> dict:
    """Eight replies to a customer who wants a shield, scored with `right_offer`."""
    replies = write(start_policy(), ["shield"] * 8, seed_everything(3)).replies
    rewards = np.array([[float(right_offer(w, done, c)) for c, w, done in replies]])
    return {
        "customer": "shield",
        "replies": [" ".join(words) for _, words, _ in replies],
        "rewards": rewards[0],
        "good": [is_good_reply(words, done, c) for c, words, done in replies],
        "advantages": group_advantages(rewards)[0],
        "mean": rewards.mean(),
        "std": rewards.std(),
    }


def shop() -> dict:
    agents = []
    for name, writes in AGENTS.items():
        [(file, code)] = writes.items()
        episodes = {grader: play(RepairShop(grader), writes) for grader in GRADERS}
        log, _ = episodes[GRADERS[0]]
        agents.append(
            {
                "name": name,
                "file": file,
                "code": code.strip(),
                "test_says": log[-2]["seen"],
                "rewards": {grader: reward for grader, (_, reward) in episodes.items()},
            }
        )
    return {"graders": GRADERS, "agents": agents}


def check() -> dict:
    first = start_policy()
    policy = copy_policy(first)
    rng = seed_everything(SEED)
    updates = []
    for _ in range(3):  # after the first update the policy has left the reference, so KL counts
        s = write(policy, [c for c in CUSTOMERS for _ in range(4)], rng)
        rewards = np.array([float(right_offer(w, done, c)) for c, w, done in s.replies])
        adv = group_advantages(rewards.reshape(len(CUSTOMERS), 4)).ravel()
        grpo_update(policy, first, s, adv, beta=0.3, lr=2.0)
        updates.append(
            {
                "replies": [
                    {"customer": c, "words": w, "finished": done, "good": is_good_reply(w, done, c)}
                    for c, w, done in s.replies
                ],
                "rewards": rewards,
                "advantages": adv,
            }
        )
    replies = [r for update in updates for r in update["replies"]][:12]
    lines = [
        {
            "code": code,
            "values": [
                float(
                    eval(
                        code,
                        {
                            "PRICES": PRICES,
                            "words": r["words"],
                            "finished": r["finished"],
                            "customer": r["customer"],
                        },
                    )
                )
                for r in replies
            ],
        }
        for code in LINES
    ]
    return {
        "beta": 0.3,
        "lr": 2.0,
        "updates": updates,
        "after": {"last": policy.last, "customer": policy.customer, "place": policy.place},
        "lines": lines,
    }


def main() -> None:
    for name, payload, digits in (
        ("start", start(), None),
        ("runs", runs(), 4),
        ("group", group(), 4),
        ("shop", shop(), None),
        ("check", check(), 9),
    ):
        print(f"wrote {write_json(LESSON, name, payload, seed=SEED, digits=digits)}")


if __name__ == "__main__":
    main()
