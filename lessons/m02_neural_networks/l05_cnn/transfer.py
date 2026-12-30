"""Learn five digits from a handful of examples: from zero, or on top of five others.

    uv run python -m lessons.m02_neural_networks.l05_cnn.transfer

A network trains on the digits 0 to 4. Then its last layer is replaced, and it has to learn the
digits 5 to 9 from a few images of each. The rival starts from random weights. Every number is the
mean over five draws of the examples.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l05_cnn.model import SmallCNN
from lessons.m02_neural_networks.l05_cnn.train import MAX_SHIFT, accuracy, load_mnist

PER_DIGIT = (1, 5, 20, 100)
DRAWS = 5
STEPS = 300


def nudge(x: torch.Tensor, generator: torch.Generator) -> torch.Tensor:
    """Data augmentation: every image moves by its own random shift."""
    moves = torch.randint(-MAX_SHIFT, MAX_SHIFT + 1, (len(x), 2), generator=generator).tolist()
    return torch.stack(
        [torch.roll(im, tuple(m), dims=(1, 2)) for im, m in zip(x, moves, strict=True)]
    )


def fit(model, parameters, x, y, steps, generator=None, batch=64) -> None:
    optimizer = torch.optim.Adam(parameters, lr=2e-3)
    for _ in range(steps):
        pick = torch.randint(0, len(x), (min(batch, len(x)),), generator=generator)
        images = nudge(x[pick], generator) if model.augment else x[pick]
        loss = F.cross_entropy(model(images), y[pick])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()


# region: reuse
def reuse(trained: SmallCNN) -> SmallCNN:
    """Keep the filters, start the last layer again for the new classes."""
    model = SmallCNN()
    model.load_state_dict(trained.state_dict())
    model.fc = nn.Linear(model.fc.in_features, 10)
    for filters in (model.conv1, model.conv2):
        filters.requires_grad_(False)
    return model


# endregion


def compare(data: dict[str, torch.Tensor], draws: int = DRAWS) -> list[dict]:
    seed_everything(0)
    g = torch.Generator().manual_seed(0)
    old = data["y_train"] < 5
    trained = SmallCNN()
    trained.augment = False
    fit(trained, trained.parameters(), data["x_train"][old], data["y_train"][old], 1500, g)
    x_new, y_new = data["x_train"][~old], data["y_train"][~old]
    test = data["y_test"] >= 5
    x_test, y_test = data["x_test"][test], data["y_test"][test]
    rows = []
    for n in PER_DIGIT:
        right = {"zero": [], "augmented": [], "reused": [], "both": [], "random": []}
        for draw in range(draws):
            g = torch.Generator().manual_seed(draw)
            order = torch.randperm(len(y_new), generator=g)
            pick = torch.cat([order[y_new[order] == d][:n] for d in range(5, 10)])
            for name in right:
                torch.manual_seed(draw)
                if name in ("reused", "both"):
                    model = reuse(trained)
                else:  # "random" keeps filters that never learned anything: is it the filters?
                    model = reuse(SmallCNN()) if name == "random" else SmallCNN()
                model.augment = name in ("augmented", "both")
                free = [p for p in model.parameters() if p.requires_grad]
                fit(model, free, x_new[pick], y_new[pick], STEPS, g)
                right[name].append(accuracy(model, x_test, y_test))
        rows.append({"per_digit": n} | {k: sum(v) / draws for k, v in right.items()})
    return rows


def main() -> None:
    for row in compare(load_mnist()):
        print("  ".join(f"{k} {v:.3f}" if k != "per_digit" else f"{v:>4}" for k, v in row.items()))


if __name__ == "__main__":
    main()
