"""Two stabilizers that image GANs use, as PyTorch ships them.

uv run python -m lessons.m09_generative_media.l02_gans.with_libraries
"""

from __future__ import annotations

from torch import nn
from torch.nn.utils.parametrizations import spectral_norm

from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l02_gans.gans import (
    generate,
    make_discriminator,
    make_generator,
    mode_report,
    one_thread,
    train_gan,
)


# region: spectral_norm
def with_spectral_norm(discriminator: nn.Sequential) -> nn.Sequential:
    """Divide the weights of every layer by their largest stretch, before every use. No layer
    can then stretch a difference between two points, so D cannot become steep."""
    for layer in discriminator:
        if isinstance(layer, nn.Linear):
            spectral_norm(layer)  # PyTorch now recomputes layer.weight on every call
    return discriminator


# endregion


def main(steps: int = 6000) -> None:
    rng = seed_everything(0)
    generator, discriminator = make_generator(), with_spectral_norm(make_discriminator())
    with one_thread():
        train_gan(generator, discriminator, steps=steps, rng=rng)
    report = mode_report(generate(generator, rng.normal(size=(2000, 2))))
    print(f"clouds covered {report['covered']} of 8, on a cloud {report['on_target']:.0%}")


if __name__ == "__main__":
    main()
