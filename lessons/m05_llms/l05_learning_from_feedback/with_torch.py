"""The DPO loss the way training libraries write it, in PyTorch.

`learning_from_feedback.py` works on a toy policy with one logit per reply and a gradient
derived by hand. A real model gives a probability to every next token, so a library needs one
more step, summing token log-probabilities into the log-probability of a whole reply, and it
lets autograd find the gradient. The loss itself is the same three lines.

Run the demo from the repository root:

    uv run python -m lessons.m05_llms.l05_learning_from_feedback.with_torch
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.seeds import seed_everything
from lessons.m05_llms.l05_learning_from_feedback.learning_from_feedback import (
    DEFAULT_PAIRS,
    REF_LOGITS,
    train_dpo,
)


# region: sequence_log_probs
def sequence_log_probs(
    logits: torch.Tensor, tokens: torch.Tensor, mask: torch.Tensor
) -> torch.Tensor:
    """log π(y | x) for a batch of replies.

    ``logits`` (batch, time, vocab) are the model's predictions at each position of the reply,
    ``tokens`` (batch, time) are the tokens the reply really has there, and ``mask`` (batch, time)
    is 1 on reply tokens and 0 on the prompt and on padding.
    """
    log_probs = F.log_softmax(logits, dim=-1)  # (batch, time, vocab)
    chosen = log_probs.gather(-1, tokens.unsqueeze(-1)).squeeze(-1)  # (batch, time)
    return (chosen * mask).sum(dim=-1)  # (batch,)


# endregion


# region: dpo_loss_torch
def dpo_loss(
    policy_winner: torch.Tensor,
    policy_loser: torch.Tensor,
    ref_winner: torch.Tensor,
    ref_loser: torch.Tensor,
    beta: float,
) -> torch.Tensor:
    """Mean DPO loss over a batch of pairs. Every argument is a log-probability, shape (batch,)."""
    h = (policy_winner - ref_winner) - (policy_loser - ref_loser)
    return -F.logsigmoid(beta * h).mean()


# endregion


def train_dpo_torch(
    ref_logits: np.ndarray,
    pairs: Sequence[tuple[int, int]],
    *,
    beta: float = 1.0,
    lr: float = 0.5,
    steps: int = 200,
) -> np.ndarray:
    """The toy policy trained with autograd and SGD. Returns the probabilities after training."""
    ref_log_probs = F.log_softmax(torch.tensor(ref_logits, dtype=torch.float64), dim=-1)
    logits = torch.tensor(ref_logits, dtype=torch.float64, requires_grad=True)
    winners = torch.tensor([w for w, _ in pairs])
    losers = torch.tensor([l for _, l in pairs])
    optimizer = torch.optim.SGD([logits], lr=lr)
    for _ in range(steps):
        log_probs = F.log_softmax(logits, dim=-1)
        loss = dpo_loss(
            log_probs[winners],
            log_probs[losers],
            ref_log_probs[winners],
            ref_log_probs[losers],
            beta,
        )
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return F.softmax(logits, dim=-1).detach().numpy()


def main() -> None:
    seed_everything(0)
    by_hand = train_dpo(REF_LOGITS, DEFAULT_PAIRS)["probs"][-1]
    by_autograd = train_dpo_torch(REF_LOGITS, DEFAULT_PAIRS)
    print("probabilities after 200 steps")
    print("  NumPy, gradient by hand:", np.round(by_hand, 4))
    print("  PyTorch, autograd:      ", np.round(by_autograd, 4))
    print("  largest difference:     ", f"{np.abs(by_hand - by_autograd).max():.1e}")

    # A reply of 3 tokens over a vocabulary of 4: pick the logits so the tokens get 0.5, 0.2, 0.1.
    probs = torch.tensor([[[0.5, 0.2, 0.2, 0.1], [0.2, 0.3, 0.3, 0.2], [0.1, 0.4, 0.4, 0.1]]])
    tokens, mask = torch.tensor([[0, 0, 0]]), torch.ones(1, 3)
    print(
        "log-probability of the 3-token reply:",
        f"{sequence_log_probs(probs.log(), tokens, mask).item():.3f}",
    )


if __name__ == "__main__":
    main()
