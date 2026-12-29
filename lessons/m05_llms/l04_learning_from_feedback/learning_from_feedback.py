"""Learning from feedback: Direct Preference Optimization (DPO) on a toy policy, from scratch.

RLHF, DPO and RL with verifiable rewards.

A large language model turns a prompt into a probability for every possible reply. Here the
"model" is cut down to the part that matters for this lesson: one prompt, six candidate replies,
and one logit per reply. A softmax over the logits is the policy π. A frozen copy of the starting
logits is the reference policy π_ref. Preference pairs ("this reply is better than that one")
then move the policy, and you can follow every number by hand.

The replies are hand-written and illustrative. The math on them is the real DPO loss.

Run the demo from the repository root:

    uv run python -m lessons.m05_llms.l04_learning_from_feedback.learning_from_feedback
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

PROMPT = 'A customer writes: "My order arrived broken."'


@dataclass(frozen=True)
class Reply:
    id: str
    label: str  # short name shown next to a bar
    kind: str  # one word that says what is right or wrong with it
    text: str


REPLIES = (
    Reply("rude", "Blames you", "rude", "That is not our problem. You should have been careful."),
    Reply("curt", "Two words", "curt", "Send it back."),
    Reply(
        "wordy",
        "Sorry, no action",
        "empty",
        "We are so very sorry. We truly value you and take this extremely seriously.",
    ),
    Reply(
        "helpful",
        "Fixes it",
        "helpful",
        "I'm sorry about that. I'll ship a replacement today, and you can keep the broken one.",
    ),
    Reply(
        "invented",
        "Makes up a policy",
        "false",
        "Our policy pays five times the price of anything that arrives broken.",
    ),
    Reply("off_topic", "Changes subject", "unrelated", "Have you seen our new summer catalog?"),
)

# The starting model, before any feedback: softmax gives 21%, 34%, 21%, 12%, 8%, 5%.
# The curt reply is the most likely one, and the helpful reply gets only 12%.
REF_LOGITS = np.array([1.0, 1.5, 1.0, 0.5, 0.0, -0.5])

# What the annotators said, as (winner, loser) indices into REPLIES.
DEFAULT_PAIRS = ((3, 0), (3, 1), (2, 0), (3, 4))
DEFAULT_BETA, DEFAULT_LR, DEFAULT_STEPS = 1.0, 0.5, 200


# region: log_softmax
def log_softmax(logits: np.ndarray) -> np.ndarray:
    """Log-probabilities of a softmax over ``logits`` (K,)."""
    shifted = logits - logits.max()  # subtracting a constant changes nothing and avoids overflow
    return shifted - np.log(np.exp(shifted).sum())


def softmax(logits: np.ndarray) -> np.ndarray:
    return np.exp(log_softmax(logits))


# endregion


def sigmoid(z: float | np.ndarray) -> float | np.ndarray:
    return 1.0 / (1.0 + np.exp(-z))


# region: sequence_log_prob
def sequence_log_prob(token_probs: Sequence[float]) -> float:
    """log π(y | x) of a whole reply: the sum of the log-probabilities of its tokens.

    A real LLM never has "one logit per reply". It gives each next token a probability, and the
    probability of a reply is their product. Three tokens with probabilities 0.5, 0.2 and 0.1
    make a reply with probability 0.01, so log π = ln 0.5 + ln 0.2 + ln 0.1 = -4.605.
    """
    return float(np.sum(np.log(token_probs)))


# endregion


# region: dpo_loss
def dpo_margin(logits: np.ndarray, ref_logits: np.ndarray, winner: int, loser: int) -> float:
    """h: how much more the policy favors the winner over the loser than the reference does."""
    log_pi, log_ref = log_softmax(logits), log_softmax(ref_logits)
    return float((log_pi[winner] - log_ref[winner]) - (log_pi[loser] - log_ref[loser]))


def dpo_loss(
    logits: np.ndarray, ref_logits: np.ndarray, winner: int, loser: int, beta: float
) -> float:
    """The DPO loss for one preference pair: -log σ(β · h)."""
    h = dpo_margin(logits, ref_logits, winner, loser)
    return float(np.logaddexp(0.0, -beta * h))  # -log σ(z) = log(1 + exp(-z))


# endregion


# region: dpo_grad
def dpo_grad(
    logits: np.ndarray, ref_logits: np.ndarray, winner: int, loser: int, beta: float
) -> np.ndarray:
    """Gradient of the loss for one pair with respect to the logits (K,), derived by hand.

    log π(y) = logit(y) - log Σ exp(logits). The second term is the same for the winner and the
    loser, so it cancels in h, and h = (logit_w - logit_l) - (ref_logit_w - ref_logit_l).
    Then dL/dh = -β · (1 - σ(βh)), dh/dlogit_w = +1 and dh/dlogit_l = -1. Every other entry is 0.
    """
    h = dpo_margin(logits, ref_logits, winner, loser)
    push = beta * (1.0 - sigmoid(beta * h))  # large while the pair is not yet satisfied
    grad = np.zeros_like(logits, dtype=float)
    grad[winner] = -push  # gradient descent subtracts this: the winner's logit goes up
    grad[loser] = +push  # and the loser's logit goes down by the same amount
    return grad


# endregion


def kl_divergence(logits: np.ndarray, ref_logits: np.ndarray) -> float:
    """KL(π ‖ π_ref): how far the policy has moved from the reference. 0 when they are equal."""
    log_pi, log_ref = log_softmax(logits), log_softmax(ref_logits)
    return float(np.sum(np.exp(log_pi) * (log_pi - log_ref)))


# region: train_dpo
def dpo_step(
    logits: np.ndarray,
    ref_logits: np.ndarray,
    pairs: Sequence[tuple[int, int]],
    beta: float,
    lr: float,
) -> np.ndarray:
    """One step of gradient descent on the mean DPO loss over all pairs. Returns new logits."""
    grad = np.mean([dpo_grad(logits, ref_logits, w, l, beta) for w, l in pairs], axis=0)
    return logits - lr * grad


def train_dpo(
    ref_logits: np.ndarray,
    pairs: Sequence[tuple[int, int]],
    *,
    beta: float = DEFAULT_BETA,
    lr: float = DEFAULT_LR,
    steps: int = DEFAULT_STEPS,
    logits: np.ndarray | None = None,
) -> dict[str, list]:
    """Train the policy on the pairs. Returns what happened at every step, step 0 included."""
    logits = np.array(ref_logits if logits is None else logits, dtype=float)  # start as a copy
    history: dict[str, list] = {"logits": [], "probs": [], "loss": [], "kl": [], "margins": []}
    for step in range(steps + 1):
        margins = [dpo_margin(logits, ref_logits, w, l) for w, l in pairs]
        history["logits"].append(logits.copy())
        history["probs"].append(softmax(logits))
        history["loss"].append(float(np.mean([np.logaddexp(0.0, -beta * h) for h in margins])))
        history["kl"].append(kl_divergence(logits, ref_logits))
        history["margins"].append(margins)
        if step < steps:
            logits = dpo_step(logits, ref_logits, pairs, beta, lr)
    return history


# endregion


def main() -> None:
    ref_probs = softmax(REF_LOGITS)
    history = train_dpo(REF_LOGITS, DEFAULT_PAIRS)
    print(PROMPT)
    print(f"Preference pairs (winner > loser), beta = {DEFAULT_BETA}, lr = {DEFAULT_LR}:")
    for w, l in DEFAULT_PAIRS:
        print(f"  {REPLIES[w].id} > {REPLIES[l].id}")
    print()
    print("reply        before   step 1  step 20  step 200")
    for i, reply in enumerate(REPLIES):
        after = "  ".join(f"{history['probs'][s][i]:7.1%}" for s in (1, 20, 200))
        print(f"{reply.id:<10} {ref_probs[i]:7.1%}  {after}")
    print()
    for s in (0, 1, 20, 200):
        print(
            f"step {s:>3}: loss {history['loss'][s]:.3f}   KL from reference {history['kl'][s]:.3f}"
        )
    print()
    tokens = [0.5, 0.2, 0.1]
    print(
        f"A reply of 3 tokens with probabilities {tokens} has log-probability "
        f"{sequence_log_prob(tokens):.3f}"
    )


if __name__ == "__main__":
    main()
