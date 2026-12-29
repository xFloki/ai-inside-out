"""A stabilizer that image GANs use, as PyTorch ships it.

uv run python -m lessons.m09_generative_media.l02_gans.with_libraries

Trains with and without it, with the four seeds of the page. About a minute.
"""

from __future__ import annotations

from torch import nn
from torch.nn.utils.parametrizations import spectral_norm


# region: spectral_norm
def with_spectral_norm(discriminator: nn.Sequential) -> nn.Sequential:
    """Divide the weights of every layer by their largest stretch, before every use. No layer
    can then stretch a difference between two points, so D cannot become steep."""
    for layer in discriminator:
        if isinstance(layer, nn.Linear):
            spectral_norm(layer)  # PyTorch now recomputes layer.weight on every call
    return discriminator


# endregion


def main() -> None:
    from lessons.m09_generative_media.l02_gans import export  # export imports this module

    presets = [p for p in export.PRESETS if p["id"] == "equal"] + [export.SPECTRAL]
    for row in export.over_seeds(export.STEPS, export.SEEDS, processes=4, presets=presets):
        print(f"{row['id']:>9} seed {row['seed']}: ends on {row['covered_end']} of 8 clouds")


if __name__ == "__main__":
    main()
