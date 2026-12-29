"""The same update written as a PyTorch training step, and what changes in a deep Q-network."""

from __future__ import annotations

import torch
from torch import nn


# region: td_step
def td_step(q_net, optimizer, state, action, reward, next_state, done, gamma=0.9) -> float:
    """One gradient step on the squared error between the prediction and the target."""
    with torch.no_grad():  # the target is treated as a fixed number
        future = 0.0 if done else q_net(next_state).max()
        target = torch.as_tensor(reward + gamma * future)
    loss = 0.5 * (target - q_net(state)[action]) ** 2
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()
    return loss.item()


# endregion


# region: networks
def q_table(n_states: int, n_actions: int) -> nn.Module:
    """A table is a layer too: one row of numbers per state, looked up by index."""
    table = nn.Embedding(n_states, n_actions)
    nn.init.zeros_(table.weight)
    return table


def q_network(n_inputs: int, n_actions: int) -> nn.Module:
    """A deep Q-network: similar states share weights, so it can handle states it never saw."""
    return nn.Sequential(nn.Linear(n_inputs, 64), nn.ReLU(), nn.Linear(64, n_actions))


# endregion
