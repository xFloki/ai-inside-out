"""GANs: a generator learns to fool a discriminator that is learning to catch it.

A generative adversarial network on 2D points. The data is a ring of eight small clouds.
The generator turns random noise into points; the discriminator outputs the probability
that a point is real. They are trained in turns, each against the other.

Run the demo from the repository root (about 20 seconds on a CPU):

    uv run python -m lessons.m09_generative_media.l02_gans.gans
"""

from __future__ import annotations

from contextlib import contextmanager

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything

NOISE_DIM = 2
N_MODES = 8
RADIUS = 0.8
MODE_STD = 0.04


# region: data
def mode_centers() -> np.ndarray:
    """Eight points evenly spaced on a circle of radius 0.8. Shape (8, 2)."""
    angles = 2 * np.pi * np.arange(N_MODES) / N_MODES
    return RADIUS * np.stack([np.cos(angles), np.sin(angles)], axis=1)


def ring_of_gaussians(n: int, rng: np.random.Generator) -> np.ndarray:
    """``n`` real points: pick one of the eight centers, then add a little Gaussian noise."""
    which = rng.integers(0, N_MODES, size=n)
    return mode_centers()[which] + rng.normal(scale=MODE_STD, size=(n, 2))


# endregion


# region: networks
def make_generator(hidden: int = 64) -> nn.Sequential:
    """Noise z (batch, 2) -> a point (batch, 2)."""
    return nn.Sequential(
        nn.Linear(NOISE_DIM, hidden),
        nn.ReLU(),
        nn.Linear(hidden, hidden),
        nn.ReLU(),
        nn.Linear(hidden, 2),
    )


def make_discriminator(hidden: int = 64) -> nn.Sequential:
    """A point (batch, 2) -> one logit (batch, 1). Sigmoid of the logit is P(real)."""
    return nn.Sequential(
        nn.Linear(2, hidden), nn.ReLU(), nn.Linear(hidden, hidden), nn.ReLU(), nn.Linear(hidden, 1)
    )


# endregion


# region: losses
def discriminator_loss(real_logits: torch.Tensor, fake_logits: torch.Tensor) -> torch.Tensor:
    """Cross-entropy of a real-or-fake classifier: -log D(real) - log(1 - D(fake))."""
    real_term = F.binary_cross_entropy_with_logits(real_logits, torch.ones_like(real_logits))
    fake_term = F.binary_cross_entropy_with_logits(fake_logits, torch.zeros_like(fake_logits))
    return real_term + fake_term


def generator_loss(fake_logits: torch.Tensor) -> torch.Tensor:
    """The generator wants its fakes called real: -log D(fake). (The "non-saturating" loss.)"""
    return F.binary_cross_entropy_with_logits(fake_logits, torch.ones_like(fake_logits))


# endregion


# region: penalty
def gradient_penalty(discriminator: nn.Module, real: torch.Tensor) -> torch.Tensor:
    """R1: how steep D is at the real points, as the mean squared length of its slope there.
    At the balance D should be flat on the data; this term pulls it that way."""
    real = real.detach().requires_grad_()
    (slope,) = torch.autograd.grad(discriminator(real).sum(), real, create_graph=True)
    return slope.square().sum(dim=1).mean()


# endregion


# region: train
def train_gan(
    generator: nn.Module,
    discriminator: nn.Module,
    *,
    steps: int,
    rng: np.random.Generator,
    batch_size: int = 256,
    lr_g: float = 1e-3,
    lr_d: float = 1e-3,
    d_steps: int = 1,
    r1: float = 0.0,
    on_step=None,
) -> dict[str, list[float]]:
    """Alternate: ``d_steps`` updates of the discriminator, then one update of the generator.
    ``r1`` is the weight of the gradient penalty on the discriminator; 0 turns it off."""
    opt_g = torch.optim.Adam(generator.parameters(), lr=lr_g, betas=(0.5, 0.999))
    opt_d = torch.optim.Adam(discriminator.parameters(), lr=lr_d, betas=(0.5, 0.999))
    history = {"d_loss": [], "g_loss": []}
    for step in range(steps):
        for _ in range(d_steps):
            real = _tensor(ring_of_gaussians(batch_size, rng))
            fake = generator(_tensor(rng.normal(size=(batch_size, NOISE_DIM))))
            # detach(): this update must not change the generator
            d_loss = discriminator_loss(discriminator(real), discriminator(fake.detach()))
            penalty = r1 / 2 * gradient_penalty(discriminator, real) if r1 > 0 else 0.0
            opt_d.zero_grad()
            (d_loss + penalty).backward()
            opt_d.step()

        fake = generator(_tensor(rng.normal(size=(batch_size, NOISE_DIM))))
        g_loss = generator_loss(discriminator(fake))  # gradients flow through D into G
        opt_g.zero_grad()
        g_loss.backward()
        opt_g.step()  # only the generator's weights move

        history["d_loss"].append(d_loss.item())
        history["g_loss"].append(g_loss.item())
        if on_step is not None:
            on_step(step + 1, history)
    return history


# endregion


def _tensor(array: np.ndarray) -> torch.Tensor:
    return torch.from_numpy(np.asarray(array, dtype=np.float32))


def generate(generator: nn.Module, z: np.ndarray) -> np.ndarray:
    with torch.no_grad():
        return generator(_tensor(z)).numpy()


def probability_real(discriminator: nn.Module, points: np.ndarray) -> np.ndarray:
    discriminator.eval()  # looking must not change D: spectral norm updates itself in train mode
    with torch.no_grad():
        p = torch.sigmoid(discriminator(_tensor(points)))[:, 0].numpy()
    discriminator.train()
    return p


# region: metrics
def mode_report(points: np.ndarray) -> dict:
    """Which clouds do generated points land in? A point counts if it is within 3 standard
    deviations of a center. ``covered`` counts the clouds that get at least 2% of the points."""
    d = np.linalg.norm(points[:, None, :] - mode_centers()[None, :, :], axis=2)  # (n, 8)
    nearest = d.argmin(axis=1)
    on_target = d.min(axis=1) < 3 * MODE_STD
    share = np.bincount(nearest[on_target], minlength=N_MODES) / len(points)
    return {
        "share": share.tolist(),
        "covered": int((share >= 0.02).sum()),
        "on_target": float(on_target.mean()),
    }


# endregion


# region: xy_game
def xy_game(
    x: float, y: float, lr: float, steps: int, alternating: bool = False, penalty: float = 0.0
) -> np.ndarray:
    """The smallest two-player game: one player moves x to make x*y small, the other moves y
    to make x*y large. The balance point is (0, 0). ``penalty`` pulls y back to 0, like the
    gradient penalty pulls D flat. Returns the path, shape (steps + 1, 2)."""
    path = [(x, y)]
    for _ in range(steps):
        new_x = x - lr * y  # gradient of x*y with respect to x is y; x walks downhill
        if alternating:
            y = y + lr * (new_x - penalty * y)  # y answers the move x just made
        else:
            y = y + lr * (x - penalty * y)  # both move at once, each using the other's old position
        x = new_x
        path.append((x, y))
    return np.array(path)


# endregion


@contextmanager
def one_thread():
    """Run PyTorch on one CPU thread. With several, sums are added in another order, the last
    digits change, and a GAN blows such differences up into a different result."""
    before = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield
    finally:
        torch.set_num_threads(before)


def main() -> None:
    path = xy_game(1.0, 1.0, lr=0.5, steps=4)
    print("The x*y game, both players stepping at once with learning rate 0.5:")
    for step, (x, y) in enumerate(path):
        print(
            f"  step {step}: x = {x:6.3f}  y = {y:6.3f}  distance from balance = {np.hypot(x, y):.3f}"
        )

    rng = seed_everything(0)
    generator, discriminator = make_generator(), make_discriminator()
    fixed_z = rng.normal(size=(2000, NOISE_DIM))
    print("\nTraining a GAN on the ring of eight clouds, with D learning 3x faster than G")
    print("   step   D loss   G loss   clouds covered   points on a cloud")

    def report(step: int, history: dict[str, list[float]]) -> None:
        if step % 1000 == 0:
            r = mode_report(generate(generator, fixed_z))
            d, g = np.mean(history["d_loss"][-200:]), np.mean(history["g_loss"][-200:])
            print(
                f"  {step:5d}   {d:6.3f}   {g:6.3f}   {r['covered']:8d} of 8   {r['on_target']:12.0%}"
            )

    with one_thread():
        train_gan(generator, discriminator, steps=5000, rng=rng, lr_d=3e-3, on_step=report)
    print(
        "\nAt perfect balance D outputs 0.5 everywhere: D loss = 2 ln 2 = 1.386, G loss = ln 2 = 0.693"
    )


if __name__ == "__main__":
    main()
