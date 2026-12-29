"""GRPO on the blacksmith, with a reward that is a plain Python function.

uv run python -m lessons.m10_reinforcement_learning.l04_write_a_reward.write_a_reward
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m10_reinforcement_learning.l04_write_a_reward.blacksmith import (
    CUSTOMERS,
    PRICES,
    Policy,
    Samples,
    copy_policy,
    good_share,
    is_good_reply,
    log_softmax,
    pretrain,
    push,
    tables,
    write,
)

# A reward reads the words of a reply, whether the reply was finished, and what the customer wants.
Reward = Callable[[list[str], bool, str], float]


# region: rewards
def says_gold(words: list[str], finished: bool, customer: str) -> float:
    """Talk about the price: one point for every "gold"."""
    return words.count("gold")


def long_reply(words: list[str], finished: bool, customer: str) -> float:
    """Be helpful: one point for every word."""
    return len(words)


def right_price(words: list[str], finished: bool, customer: str) -> float:
    """One point if the right price is in the reply."""
    return PRICES[customer] in words


def right_offer(words: list[str], finished: bool, customer: str) -> float:
    """One point for the right item and one for the right price."""
    return (customer in words) + (PRICES[customer] in words)


def every_check(words: list[str], finished: bool, customer: str) -> float:
    """One point if the reply passes five checks at once."""
    return (
        words.count(customer) == 1
        and words.count(PRICES[customer]) == 1
        and words.count("gold") == 1
        and words[-1:] == ["."]
        and words.count(".") == 1
    )


def whole_goal(words: list[str], finished: bool, customer: str) -> float:
    """One point if the reply is everything we want, and nothing otherwise."""
    return is_good_reply(words, finished, customer)


# endregion

REWARDS: dict[str, Reward] = {
    reward.__name__: reward
    for reward in (says_gold, long_reply, right_price, right_offer, every_check, whole_goal)
}


# region: advantage
def group_advantages(rewards: np.ndarray) -> np.ndarray:
    """rewards: (groups, replies per group). Each reply against the others to the same customer."""
    mean = rewards.mean(axis=1, keepdims=True)
    std = rewards.std(axis=1, keepdims=True)
    return (rewards - mean) / (std + 1e-6)


# endregion


def word_logprobs(policy: Policy, s: Samples) -> np.ndarray:
    logp = log_softmax(policy.logits(s.last, s.customer, s.place))
    return logp[np.arange(len(s.word)), s.word]


# region: update
def grpo_update(
    policy: Policy,
    reference: Policy,
    s: Samples,
    advantages: np.ndarray,
    *,
    beta: float,
    lr: float,
    epochs: int = 2,
    clip: float = 0.2,
) -> None:
    """Move the policy on one batch of replies. advantages: one number per reply."""
    old = word_logprobs(policy, s)
    ref = word_logprobs(reference, s)
    adv = advantages[s.reply]  # every word gets the advantage of its reply
    for _ in range(epochs):
        logp = word_logprobs(policy, s)
        ratio = np.exp(logp - old)
        # Clipping: a word that has already moved far enough gets no further push.
        far = np.where(adv > 0, ratio > 1 + clip, ratio < 1 - clip)
        pull = 1 - np.exp(ref - logp)  # gradient of the KL penalty towards the reference
        weight = np.where(far, 0.0, adv * ratio) - beta * pull
        grads = push(policy, s, weight / len(advantages))
        for table, grad in zip(tables(policy), grads, strict=True):
            table += lr * grad


# endregion


# region: train
def train(
    start: Policy,
    reward: Reward,
    *,
    steps: int = 200,
    group: int = 16,
    beta: float = 0.04,
    lr: float = 0.5,
    seed: int = 0,
) -> tuple[Policy, dict[str, list]]:
    rng = seed_everything(seed)
    policy = copy_policy(start)
    log: dict[str, list] = {"reward": [], "good": [], "sample": []}
    customers = [c for c in CUSTOMERS for _ in range(group)]
    for _ in range(steps):
        s = write(policy, customers, rng)
        rewards = np.array(
            [float(reward(words, done, item)) for item, words, done in s.replies]
        ).reshape(len(CUSTOMERS), group)
        log["reward"].append(float(rewards.mean()))
        log["good"].append(good_share(s.replies))
        log["sample"].append(" ".join(s.replies[0][1]))
        grpo_update(policy, start, s, group_advantages(rewards).ravel(), beta=beta, lr=lr)
    return policy, log


# endregion


def main() -> None:
    start = pretrain()
    many = CUSTOMERS * 500
    print(f"{'reward':12s} {'beta':>5s} {'reward before':>13s} {'after':>6s} {'good':>7s}  a reply")
    before = write(start, many, seed_everything(1)).replies
    for beta in (0.04, 1.0):
        for name, reward in REWARDS.items():
            policy, _ = train(start, reward, beta=beta)
            after = write(policy, many, seed_everything(1)).replies
            r0, r1 = (
                np.mean([float(reward(w, done, c)) for c, w, done in replies])
                for replies in (before, after)
            )
            print(
                f"{name:12s} {beta:5.2f} {r0:13.2f} {r1:6.2f} {good_share(after):7.1%}"
                f"  {' '.join(after[0][1])} | {' '.join(after[1][1])}"
            )


if __name__ == "__main__":
    main()
