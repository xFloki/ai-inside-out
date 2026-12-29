"""The KL term and the reparameterized sample with torch.distributions.

uv run python -m lessons.m09_generative_media.l01_autoencoders_vae.with_libraries
"""

from __future__ import annotations

import torch
from torch.distributions import Normal, kl_divergence

from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l01_autoencoders_vae.vae import kl_divergence as kl_by_hand


# region: torch_distributions
def kl_with_torch_distributions(mu: torch.Tensor, log_var: torch.Tensor) -> torch.Tensor:
    """KL( N(mu, sigma²) || N(0, 1) ) per example, using torch.distributions."""
    # Papers call the cloud of one image the posterior, and the standard normal the prior.
    posterior = Normal(mu, torch.exp(0.5 * log_var))
    prior = Normal(torch.zeros_like(mu), torch.ones_like(mu))
    return kl_divergence(posterior, prior).sum(dim=1)  # (batch,)


def sample_with_torch_distributions(mu: torch.Tensor, log_var: torch.Tensor) -> torch.Tensor:
    """rsample() is the reparameterization trick: mu + sigma * eps, with gradients."""
    return Normal(mu, torch.exp(0.5 * log_var)).rsample()


# endregion


def main() -> None:
    seed_everything(0)
    mu = torch.tensor([[1.0, 0.0], [-1.434, 0.925]])
    log_var = torch.log(torch.tensor([[0.5, 1.0], [0.058, 0.042]]) ** 2)
    print("KL by hand:            ", kl_by_hand(mu, log_var).numpy().round(4))
    print("KL, torch.distributions:", kl_with_torch_distributions(mu, log_var).numpy().round(4))
    print("one sample per row:     ", sample_with_torch_distributions(mu, log_var).numpy().round(3))


if __name__ == "__main__":
    main()
