"""A tiny sparse autoencoder (SAE) on GPT-2's residual stream.

A direction in the residual stream rarely means one thing: the model packs more
concepts than it has dimensions. An SAE rewrites each 768-number vector as a sum
of a few items from a much larger dictionary of learned directions ("features"),
in the hope that each feature means one thing. This one is small enough to train
on a laptop CPU in about two minutes, and honest about what that buys.

    uv run python -m lessons.m05_llms.l08_interpretability.sae
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.data import tiny_shakespeare
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l08_interpretability.logit_lens import load_gpt2, residual_stream

LAYER = 6  # read the stream after block 6, the middle of the model
N_FEATURES = 2048
WINDOW = 256
N_WINDOWS = 80
UNSEEN_START = 600_000  # far from the training text, in other plays
L1 = 3.0
STEPS = 3000


def collect_activations(
    model, tokenizer, start: int = 0, n_windows: int = N_WINDOWS
) -> tuple[torch.Tensor, list[int]]:
    """The stream after block ``LAYER``.

    The default is the first 20,400 tokens of Tiny Shakespeare. ``start`` is a position in the
    text, in characters.

    Returns ``(n_tokens, d_model)`` and the token ids. The first position of every window
    is dropped: GPT-2 gives it a vector about 30 times longer than any other.
    """
    ids = tokenizer.encode(tiny_shakespeare()[start : start + 120_000])
    activations, kept = [], []
    for w in range(n_windows):
        window = ids[w * (WINDOW - 1) : (w + 1) * (WINDOW - 1)]
        stream = residual_stream(model, [tokenizer.bos_token_id, *window])[LAYER]
        activations.append(stream[1:])
        kept.extend(window)
    return torch.cat(activations), kept


# region: sae
class SparseAutoencoder(nn.Module):
    """``x ≈ decoder(relu(encoder(x)))`` with many more features than dimensions."""

    def __init__(self, d_model: int, n_features: int) -> None:
        super().__init__()
        self.encoder = nn.Linear(d_model, n_features)
        self.decoder = nn.Linear(n_features, d_model)

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        """Feature activations, ``(batch, n_features)``. ReLU makes most of them exactly 0."""
        return F.relu(self.encoder(x - self.decoder.bias))

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        features = self.encode(x)
        return self.decoder(features), features


def sae_loss(sae: SparseAutoencoder, x: torch.Tensor, l1: float) -> torch.Tensor:
    """Rebuild the input well, using as few features as possible."""
    rebuilt, features = sae(x)
    reconstruction = (rebuilt - x).pow(2).sum(dim=-1).mean()
    # Each feature's activation, weighted by the length of its decoder direction, so the
    # model cannot dodge the penalty by shrinking activations and growing directions.
    sparsity = (features * sae.decoder.weight.norm(dim=0)).sum(dim=-1).mean()
    return reconstruction + l1 * sparsity


# endregion


def normalize(activations: torch.Tensor, like: torch.Tensor | None = None) -> torch.Tensor:
    """Center, and scale so that an average vector has squared length ``d_model``.

    For new data, pass the training activations as ``like`` to reuse their center and scale.
    """
    like = activations if like is None else like
    mean = like.mean(dim=0)
    return (activations - mean) / (like - mean).pow(2).mean().sqrt()


def train_sae(
    x: torch.Tensor, *, n_features: int = N_FEATURES, steps: int = STEPS, l1: float = L1
) -> SparseAutoencoder:
    generator = torch.Generator().manual_seed(0)
    sae = SparseAutoencoder(x.shape[1], n_features)
    optimizer = torch.optim.Adam(sae.parameters(), lr=4e-4)
    for step in range(steps):
        batch = x[torch.randint(0, len(x), (512,), generator=generator)]
        loss = sae_loss(sae, batch, l1 * min(1.0, step / (0.2 * steps)))  # ease the penalty in
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return sae.eval()


# region: report
@torch.no_grad()
def sae_report(sae: SparseAutoencoder, x: torch.Tensor) -> dict:
    """How good is the dictionary? Three numbers people report for every SAE."""
    rebuilt, features = sae(x)
    unexplained = (rebuilt - x).pow(2).sum() / (x - x.mean(dim=0)).pow(2).sum()
    active = features > 0
    return {
        "variance_explained": float(1 - unexplained),
        "active_per_token": float(active.sum(dim=1).float().mean()),  # called L0
        "dead_features": int((~active.any(dim=0)).sum()),  # never fire on this data
        "n_features": features.shape[1],
    }


@torch.no_grad()
def top_examples(
    sae: SparseAutoencoder, x: torch.Tensor, feature: int, k: int = 8
) -> list[tuple[int, float]]:
    """The ``k`` token positions where a feature is most active. Reading them is how a feature gets its name."""
    activation = sae.encode(x)[:, feature]
    top = activation.topk(k)
    return [(int(i), float(a)) for a, i in zip(top.values, top.indices) if a > 0]


# endregion


def main() -> None:
    seed_everything(0)
    model, tokenizer = load_gpt2()
    activations, ids = collect_activations(model, tokenizer)
    x = normalize(activations)
    print(f"{len(x):,} activation vectors of {x.shape[1]} numbers from block {LAYER}")
    sae = train_sae(x)
    report = sae_report(sae, x)
    print(
        f"{report['n_features']} features: {report['variance_explained']:.0%} of the variance explained, "
        f"{report['active_per_token']:.0f} features active per token, {report['dead_features']} never fire\n"
    )
    unseen = normalize(
        collect_activations(model, tokenizer, UNSEEN_START, N_WINDOWS // 2)[0], activations
    )
    fresh = sae_report(sae, unseen)
    print(
        f"on {len(unseen):,} tokens from other plays, which it never saw: {fresh['variance_explained']:.0%} explained, "
        f"{fresh['active_per_token']:.0f} active per token\n"
    )
    with torch.no_grad():
        frequency = (sae.encode(x) > 0).float().mean(dim=0)
    alive = [int(f) for f in frequency.argsort(descending=True) if 0 < frequency[f] < 0.05][:300]
    for feature in alive[:: len(alive) // 10][:10]:
        examples = top_examples(sae, x, feature, k=6)
        shown = [
            tokenizer.decode(ids[max(0, i - 3) : i]) + "[" + tokenizer.decode([ids[i]]) + "]"
            for i, _ in examples
        ]
        print(
            f"feature {feature:4d} (fires on {frequency[feature]:.2%} of tokens): "
            + " | ".join(s.replace(chr(10), "⏎") for s in shown)
        )


if __name__ == "__main__":
    main()
