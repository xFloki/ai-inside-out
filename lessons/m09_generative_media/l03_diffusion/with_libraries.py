"""The same schedule and sampling loop with the diffusers library.

    uv run python -m lessons.m09_generative_media.l03_diffusion.with_libraries

diffusers is an optional extra (`uv pip install diffusers`). Without it this file still
shows what the library call would be and compares our schedule with its formula.
"""

from __future__ import annotations

import numpy as np

from lessons.m09_generative_media.l03_diffusion.diffusion import (
    T,
    alpha_bars,
    linear_betas,
    p_sample_step,
)

# region: diffusers
SETTINGS = {
    "num_train_timesteps": T,
    "beta_start": 5e-4,
    "beta_end": 0.1,
    "variance_type": "fixed_large",  # fresh noise of size sqrt(beta_t), as in our p_sample_step
    "clip_sample": False,  # the default clips every guess of the clean point to [-1, 1]
}


def diffusers_schedule() -> dict[str, np.ndarray]:
    """What ``DDPMScheduler`` computes for our schedule.

    With diffusers installed the scheduler object is used. Without it, the same two lines
    of its source: betas = linspace(beta_start, beta_end, T); alphas_cumprod = cumprod(1 - betas).
    """
    try:
        from diffusers import DDPMScheduler
    except ImportError:
        betas = np.linspace(5e-4, 0.1, T, dtype=np.float32)
        return {"betas": betas, "alpha_bar": np.cumprod(1.0 - betas)}
    scheduler = DDPMScheduler(**SETTINGS)
    return {"betas": scheduler.betas.numpy(), "alpha_bar": scheduler.alphas_cumprod.numpy()}


def sample_with_diffusers(model, n: int = 500):
    """The sampling loop of the lesson, written with a diffusers scheduler.

    ``model`` is our Denoiser. With these settings ``scheduler.step`` is our ``p_sample_step``.
    """
    import torch
    from diffusers import DDPMScheduler

    scheduler = DDPMScheduler(**SETTINGS)
    scheduler.set_timesteps(T)
    x = torch.randn(n, 2)
    for t in scheduler.timesteps:  # T - 1, ..., 0 (diffusers counts steps from 0)
        with torch.no_grad():
            eps_pred = model(x, torch.full((n,), (int(t) + 1) / T))
        x = scheduler.step(eps_pred, t, x).prev_sample
    return x.numpy()


# endregion


def largest_step_difference() -> float:
    """Run one step of both samplers with the same random numbers, at several noise levels."""
    import torch
    from diffusers import DDPMScheduler

    scheduler = DDPMScheduler(**SETTINGS)
    betas = linear_betas()
    alpha_bar = alpha_bars(betas)
    x = torch.tensor([[2.0, -1.5], [0.3, 0.2]], dtype=torch.float64)
    eps = torch.tensor([[0.5, 1.0], [-0.2, 0.7]], dtype=torch.float64)
    worst = 0.0
    for t in (2, 5, 50, 150, T):
        theirs = scheduler.step(eps, t - 1, x, generator=torch.Generator().manual_seed(t))
        z = torch.randn(x.shape, generator=torch.Generator().manual_seed(t), dtype=x.dtype)
        ours = p_sample_step(x.numpy(), eps.numpy(), z.numpy(), betas[t], alpha_bar[t])
        worst = max(worst, float(np.abs(theirs.prev_sample.numpy() - ours).max()))
    return worst


def main() -> None:
    ours = alpha_bars(linear_betas())[1:]
    theirs = diffusers_schedule()["alpha_bar"]
    print("largest difference between our alpha_bar and the library formula:")
    print(f"  {np.abs(ours - theirs).max():.2e}")
    try:
        print(f"largest difference in one sampling step: {largest_step_difference():.2e}")
    except ImportError:
        print("install diffusers to compare the sampling step as well")


if __name__ == "__main__":
    main()
