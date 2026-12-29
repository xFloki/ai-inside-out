"""The same update with PyTorch: write a loss whose gradient is the policy gradient."""

from __future__ import annotations

from torch import nn
from torch.distributions import Categorical


# region: policy_step
def policy_step(policy: nn.Module, optimizer, seen, actions, advantages) -> None:
    """seen: (moves, features), actions: (moves,), advantages: (moves,)."""
    log_probs = Categorical(logits=policy(seen)).log_prob(actions)  # (moves,)
    loss = -(log_probs * advantages).sum()  # minus: the optimizer goes downhill
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()


# endregion


# region: network
def policy_network(n_features: int, n_actions: int) -> nn.Module:
    """A deeper policy. Nothing else in the update has to change."""
    return nn.Sequential(nn.Linear(n_features, 64), nn.Tanh(), nn.Linear(64, n_actions))


# endregion
