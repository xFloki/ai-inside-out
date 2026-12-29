"""Export the data that the "Learning from feedback" page shows.

    uv run python -m lessons.m05_llms.l05_learning_from_feedback.export

Writes to web/public/data/m05_llms/l05_learning_from_feedback/. Running it twice gives identical files.

* ``dpo.json``: the six replies, the reference policy, the default preference pairs and the
  full DPO trajectory for them; the small worked example; a sweep over β; the reward-model route
  (RLHF); and policy-gradient runs with a reward that a program checks.
* ``test_vectors.json``: exact inputs and outputs of ``train_dpo`` at full precision. The page
  trains in the browser with a TypeScript port of ``train_dpo``, and its tests compare the port
  with these numbers.
"""

from __future__ import annotations

import math

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import make_rng, seed_everything
from lessons.m05_llms.l05_learning_from_feedback.learning_from_feedback import (
    DEFAULT_BETA,
    DEFAULT_LR,
    DEFAULT_PAIRS,
    DEFAULT_STEPS,
    PROMPT,
    REF_LOGITS,
    REPLIES,
    dpo_grad,
    sequence_log_prob,
    softmax,
    train_dpo,
)
from lessons.m05_llms.l05_learning_from_feedback.rewards import (
    ANSWER_REF_LOGITS,
    ANSWERS,
    ARITHMETIC_PROMPT,
    best_policy_for_reward,
    check_answer,
    fit_reward_model,
    train_policy_gradient,
)

LESSON = "m05_llms/l05_learning_from_feedback"
SEED = 0

SWEEP_BETAS = (0.1, 0.25, 0.5, 1.0, 2.0, 4.0)
SWEEP_STEPS = (10, 50, 200, 1000)
SATISFIED_LOSS = 0.05  # a pair counts as "satisfied" once its loss is below this
RLHF_BETAS = (4.0, 1.0, 0.25)
PG_LR, PG_STEPS, PG_BATCH, PG_KL_COEF = 0.3, 300, 32, 0.3
RARE_LOGIT = -10.0  # the right answer starts with a probability of about 0.0004%


def build_trajectory() -> dict:
    history = train_dpo(REF_LOGITS, DEFAULT_PAIRS)
    return {
        "probs": history["probs"],  # (steps + 1, 6)
        "loss": history["loss"],  # (steps + 1,)
        "kl": history["kl"],  # (steps + 1,)
        "margins": history["margins"],  # (steps + 1, n_pairs)
    }


def build_small_example() -> dict:
    """The example the page works by hand: a uniform start, one pair, one step."""
    start = np.zeros(len(REPLIES))
    pair = (3, 0)
    history = train_dpo(start, [pair], beta=1.0, lr=0.5, steps=1)
    return {
        "pair": pair,
        "beta": 1.0,
        "lr": 0.5,
        "start_logits": start,
        "start_probs": history["probs"][0],
        "start_loss": history["loss"][0],  # ln 2
        "grad": dpo_grad(start, start, *pair, 1.0),
        "logits_after": history["logits"][1],
        "probs_after": history["probs"][1],
        "margin_after": history["margins"][1][0],
        "loss_after": history["loss"][1],
    }


def build_beta_sweep() -> dict:
    """The same pairs and learning rate under different β, read at a few step counts."""
    rows = []
    for beta in SWEEP_BETAS:
        history = train_dpo(REF_LOGITS, DEFAULT_PAIRS, beta=beta, steps=max(SWEEP_STEPS))
        rows.append(
            {
                "beta": beta,
                # The margin at which one pair's loss falls below SATISFIED_LOSS: about 3 / β.
                "satisfied_margin": -math.log(math.expm1(SATISFIED_LOSS)) / beta,
                "kl": [history["kl"][s] for s in SWEEP_STEPS],
                "loss": [history["loss"][s] for s in SWEEP_STEPS],
                "probs": [history["probs"][s] for s in SWEEP_STEPS],
            }
        )
    return {"steps": SWEEP_STEPS, "satisfied_loss": SATISFIED_LOSS, "rows": rows}


def build_reward_model() -> dict:
    rewards = fit_reward_model(len(REPLIES), DEFAULT_PAIRS)
    return {
        "rewards": rewards,
        "policies": [
            {"beta": beta, "probs": softmax(best_policy_for_reward(REF_LOGITS, rewards, beta))}
            for beta in RLHF_BETAS
        ],
    }


def build_verifiable() -> dict:
    """REINFORCE on the arithmetic prompt: plain, with a KL penalty, and from a hopeless start."""
    correct = [check_answer(answer) for answer in ANSWERS]
    rare_logits = ANSWER_REF_LOGITS.copy()
    rare_logits[correct.index(1.0)] = RARE_LOGIT
    settings = (
        ("plain", ANSWER_REF_LOGITS, 0.0),
        ("with_kl", ANSWER_REF_LOGITS, PG_KL_COEF),
        ("rare", rare_logits, 0.0),
    )
    runs = []
    for run_id, ref_logits, kl_coef in settings:
        history = train_policy_gradient(
            ref_logits, ANSWERS, make_rng(SEED), lr=PG_LR, steps=PG_STEPS, batch=PG_BATCH,
            kl_coef=kl_coef,
        )  # fmt: skip
        run = {
            "id": run_id,
            "kl_coef": kl_coef,
            "ref_logits": ref_logits,
            "probs": history["probs"],  # (steps + 1, 6)
            "batch_reward": history["batch_reward"],  # (steps,)
        }
        if kl_coef > 0:  # where the exact gradient would settle: π ∝ π_ref · exp(reward / coef)
            run["target_probs"] = softmax(ref_logits + np.array(correct) / kl_coef)
        runs.append(run)
    return {
        "prompt": ARITHMETIC_PROMPT,
        "answers": ANSWERS,
        "correct": correct,
        "lr": PG_LR,
        "steps": PG_STEPS,
        "batch": PG_BATCH,
        "runs": runs,
    }


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    seed_everything(SEED)
    token_probs = [0.5, 0.2, 0.1]
    return {
        "prompt": PROMPT,
        "replies": [
            {"id": r.id, "label": r.label, "kind": r.kind, "text": r.text} for r in REPLIES
        ],
        "ref_logits": REF_LOGITS,
        "ref_probs": softmax(REF_LOGITS),
        "default_pairs": DEFAULT_PAIRS,
        "defaults": {"beta": DEFAULT_BETA, "lr": DEFAULT_LR, "steps": DEFAULT_STEPS},
        "trajectory": build_trajectory(),
        "small_example": build_small_example(),
        "beta_sweep": build_beta_sweep(),
        "reward_model": build_reward_model(),
        "verifiable": build_verifiable(),
        "sequence_example": {
            "token_probs": token_probs,
            "log_prob": sequence_log_prob(token_probs),
        },
    }


def build_test_vectors() -> dict:
    """Exact cases for the browser port of ``train_dpo``: inputs, and the state after ``n_steps``."""
    cases = (
        ("one pair, uniform start, one step", np.zeros(6), None, [(3, 0)], 1.0, 0.5, 1),
        ("default pairs and settings", REF_LOGITS, None, DEFAULT_PAIRS, 1.0, 0.5, 200),
        ("strong leash, small steps", REF_LOGITS, None, DEFAULT_PAIRS, 4.0, 0.1, 500),
        (
            "annotators disagree, and the policy starts away from the reference",
            REF_LOGITS,
            np.array([0.2, -0.3, 0.0, 1.1, 0.4, -0.7]),
            [(0, 1), (1, 0), (2, 5), (1, 0)],
            0.25,
            1.0,
            37,
        ),
    )
    vectors = []
    for name, ref_logits, logits, pairs, beta, lr, n_steps in cases:
        history = train_dpo(ref_logits, pairs, beta=beta, lr=lr, steps=n_steps, logits=logits)
        vectors.append(
            {
                "name": name,
                "logits": ref_logits if logits is None else logits,
                "ref_logits": ref_logits,
                "pairs": pairs,
                "beta": beta,
                "lr": lr,
                "n_steps": n_steps,
                "expected": {
                    "logits": history["logits"][-1],
                    "probs": history["probs"][-1],
                    "loss": history["loss"][-1],
                    "kl": history["kl"][-1],
                    "margins": history["margins"][-1],
                    "first_loss": history["loss"][0],
                },
            }
        )
    return {"cases": vectors}


def main() -> None:
    path = write_json(LESSON, "dpo", build(), seed=SEED, digits=6)
    print(f"wrote {path}")
    path = write_json(LESSON, "test_vectors", build_test_vectors(), seed=SEED, digits=None)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
