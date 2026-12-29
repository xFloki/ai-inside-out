"""The same schedule and sampling loop with the diffusers library.

    uv run python -m lessons.m09_generative_media.l03_diffusion.with_libraries

diffusers is an optional extra (`uv pip install diffusers`). Without it this file still
shows what the library call would be and compares our schedule with its formula.
"""

from __future__ import annotations

import numpy as np

from lessons.m09_generative_media.l03_diffusion.diffusion import T, alpha_bars, linear_betas


# region: diffusers
def diffusers_schedule() -> dict[str, np.ndarray]:
    """What ``DDPMScheduler(num_train_timesteps=200, beta_start=5e-4, beta_end=0.1)`` computes.

    With diffusers installed the scheduler object is used. Without it, the same two lines
    of its source: betas = linspace(beta_start, beta_end, T); alphas_cumprod = cumprod(1 - betas).
    """
    try:
        from diffusers import DDPMScheduler
    except ImportError:
        betas = np.linspace(5e-4, 0.1, T, dtype=np.float32)
        return {"betas": betas, "alpha_bar": np.cumprod(1.0 - betas)}
    scheduler = DDPMScheduler(num_train_timesteps=T, beta_start=5e-4, beta_end=0.1)
    return {"betas": scheduler.betas.numpy(), "alpha_bar": scheduler.alphas_cumprod.numpy()}


def sample_with_diffusers(model, n: int = 500):
    """The sampling loop of the lesson, written with a diffusers scheduler.

    ``model`` is our Denoiser. ``scheduler.step`` is our ``p_sample_step``.
    """
    import torch
    from diffusers import DDPMScheduler

    scheduler = DDPMScheduler(num_train_timesteps=T, beta_start=5e-4, beta_end=0.1)
    scheduler.set_timesteps(T)
    x = torch.randn(n, 2)
    for t in scheduler.timesteps:  # T - 1, ..., 0 (diffusers counts steps from 0)
        with torch.no_grad():
            eps_pred = model(x, torch.full((n,), (int(t) + 1) / T))
        x = scheduler.step(eps_pred, t, x).prev_sample
    return x.numpy()


# endregion


def main() -> None:
    ours = alpha_bars(linear_betas())[1:]
    theirs = diffusers_schedule()["alpha_bar"]
    print("largest difference between our alpha_bar and the library formula:")
    print(f"  {np.abs(ours - theirs).max():.2e}")


if __name__ == "__main__":
    main()
