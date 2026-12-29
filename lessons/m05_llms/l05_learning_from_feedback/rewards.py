"""The two other ways to learn from feedback: a learned reward (RLHF) and a checked reward.

DPO, in `learning_from_feedback.py`, trains the policy straight from preference pairs. This file
holds the routes it is compared with, on the same kind of toy policy (one logit per reply):

* **RLHF**, the older recipe. First fit a reward model to the preference pairs, then move the
  policy toward replies with a high reward, without letting it drift far from the reference.
* **RL with verifiable rewards.** No annotators at all: a program checks the answer, and the
  policy learns by trial and error (REINFORCE).

Run the demo from the repository root:

    uv run python -m lessons.m05_llms.l05_learning_from_feedback.rewards
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m05_llms.l05_learning_from_feedback.learning_from_feedback import (
    DEFAULT_PAIRS,
    REF_LOGITS,
    REPLIES,
    log_softmax,
    sigmoid,
    softmax,
)

ARITHMETIC_PROMPT = "17 + 25 = ?"
ANSWERS = ("42", "32", "43", "41", "52", "I cannot do math")
# The starting model answers "43" most often (34%) and the right answer 12% of the time.
ANSWER_REF_LOGITS = np.array([0.5, 1.0, 1.5, 1.0, 0.0, -0.5])


# region: reward_model
def fit_reward_model(
    n_replies: int,
    pairs: Sequence[tuple[int, int]],
    *,
    lr: float = 0.5,
    steps: int = 500,
    l2: float = 0.05,
) -> np.ndarray:
    """Bradley-Terry: one reward per reply, so that P(winner beats loser) = σ(r_w - r_l) is high.

    Gradient descent on the mean of -log σ(r_w - r_l) over the pairs. The small ``l2`` penalty
    keeps the rewards finite when the annotators never disagree. A reply that appears in no
    pair keeps reward 0: the reward model knows nothing about it.
    """
    r = np.zeros(n_replies)
    for _ in range(steps):
        grad = l2 * r
        for winner, loser in pairs:
            push = (1.0 - sigmoid(r[winner] - r[loser])) / len(pairs)
            grad[winner] -= push
            grad[loser] += push
        r = r - lr * grad
    return r


# endregion


# region: rlhf_policy
def best_policy_for_reward(ref_logits: np.ndarray, rewards: np.ndarray, beta: float) -> np.ndarray:
    """Logits of the policy that maximizes E_π[reward] - β · KL(π ‖ π_ref).

    The answer has a closed form: π ∝ π_ref · exp(reward / β). A large β keeps the policy near
    the reference, a small β lets the reward win. Read backwards, it says that the reward a
    policy stands for is β · log(π / π_ref), which is exactly what DPO puts inside its sigmoid.
    """
    return ref_logits + rewards / beta


def rlhf_objective(
    logits: np.ndarray, ref_logits: np.ndarray, rewards: np.ndarray, beta: float
) -> float:
    """E_π[reward] - β · KL(π ‖ π_ref), the quantity the second stage of RLHF climbs."""
    log_pi, log_ref = log_softmax(logits), log_softmax(ref_logits)
    probs = np.exp(log_pi)
    return float(probs @ rewards - beta * np.sum(probs * (log_pi - log_ref)))


# endregion


# region: verifiable_reward
def check_answer(answer: str) -> float:
    """A reward nobody has to label: 1.0 if a program can verify the answer, else 0.0."""
    try:
        return float(int(answer) == 17 + 25)
    except ValueError:  # not a number at all
        return 0.0


# endregion


def kl_grad(logits: np.ndarray, ref_logits: np.ndarray) -> np.ndarray:
    """Gradient of KL(π ‖ π_ref) with respect to the logits: π_j · (d_j - KL), d = log π - log π_ref."""
    log_pi, log_ref = log_softmax(logits), log_softmax(ref_logits)
    probs, d = np.exp(log_pi), log_pi - log_ref
    return probs * (d - probs @ d)


# region: policy_gradient
def train_policy_gradient(
    ref_logits: np.ndarray,
    answers: Sequence[str],
    rng: np.random.Generator,
    *,
    lr: float = 0.3,
    steps: int = 300,
    batch: int = 32,
    kl_coef: float = 0.0,
) -> dict[str, list]:
    """REINFORCE with a baseline: sample answers, check them, make the rewarded ones more likely."""
    logits = np.array(ref_logits, dtype=float)
    baseline = 0.0  # running average of the reward: only "better than usual" gets reinforced
    history: dict[str, list] = {"probs": [softmax(logits)], "batch_reward": []}
    for _ in range(steps):
        probs = softmax(logits)
        sampled = rng.choice(len(answers), size=batch, p=probs)  # the model tries `batch` answers
        rewards = np.array([check_answer(answers[a]) for a in sampled])
        grad = np.zeros_like(logits)
        for a, r in zip(sampled, rewards):
            one_hot = np.eye(len(answers))[a]
            grad += (r - baseline) * (one_hot - probs)  # (reward - baseline) · ∇ log π(a)
        grad = grad / batch - kl_coef * kl_grad(logits, ref_logits)
        logits = logits + lr * grad  # gradient ascent: we maximize reward
        baseline = 0.9 * baseline + 0.1 * rewards.mean()
        history["probs"].append(softmax(logits))
        history["batch_reward"].append(float(rewards.mean()))
    return history


# endregion


def main() -> None:
    rng = seed_everything(0)

    rewards = fit_reward_model(len(REPLIES), DEFAULT_PAIRS)
    print("1. A reward model fitted to the preference pairs (Bradley-Terry):")
    for reply, r in zip(REPLIES, rewards):
        print(f"   {reply.id:<10} reward {r:+.2f}")
    print("   Then the best policy for that reward, for three strengths of the KL leash:")
    for beta in (4.0, 1.0, 0.25):
        probs = softmax(best_policy_for_reward(REF_LOGITS, rewards, beta))
        print(f"   beta {beta:<4}: " + "  ".join(f"{p:5.1%}" for p in probs))
    print()

    print(f"2. A reward that a program checks. Prompt: {ARITHMETIC_PROMPT}")
    history = train_policy_gradient(ANSWER_REF_LOGITS, ANSWERS, rng)
    for step in (0, 10, 50, 100, 300):
        probs = history["probs"][step]
        print(
            f'   step {step:>3}: P("42") = {probs[0]:5.1%}   most likely: "{ANSWERS[probs.argmax()]}"'
        )


if __name__ == "__main__":
    main()
