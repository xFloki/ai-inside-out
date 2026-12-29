"""Export the data that the "Latent diffusion and guidance" page shows.

    uv run python -m lessons.m09_generative_media.l04_latent_diffusion.export

Reads the checkpoint written by ``train.py`` (and runs the training first if there is none),
then writes to web/public/data/m09_generative_media/l04_latent_diffusion/:

* ``decoder`` (.bin + .tensors.json): the VAE decoder that turns a latent code into a digit;
* ``nets`` (.bin + .tensors.json): the conditional diffusion and flow matching networks.
  The page runs all three in the browser;
* ``latents.json``: where 2,000 real digits sit in the latent space;
* ``guidance.json``: what the guidance scale does to accuracy and variety, how straight
  the paths of both samplers are, how they cope with few steps, and the worked example;
* ``check.json``: small sampling runs, which the browser code is tested against.

MNIST is by Yann LeCun, Corinna Cortes and Christopher Burges (CC BY-SA 3.0).
"""

from __future__ import annotations

import numpy as np
import torch

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import make_rng
from lessons.m09_generative_media.l04_latent_diffusion.latent_diffusion import (
    NO_LABEL,
    ConditionalNet,
    T,
    guided,
    nearest_labels,
    path_straightness,
    predictor,
    sample_diffusion,
    sample_flow,
)
from lessons.m09_generative_media.l04_latent_diffusion.tiny_vae import decoder_weights
from lessons.m09_generative_media.l04_latent_diffusion.train import (
    KINDS,
    checkpoint_path,
    load_mnist,
    load_models,
    train_everything,
)

LESSON = "m09_generative_media/l04_latent_diffusion"
SEED = 0
N_MAP = 2000  # real latent codes drawn on the page
N_REFERENCE = 6000  # real latent codes that generated ones are compared with
N_PER_CLASS = 200  # generated points per class for every measurement
SCALES = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0]
FEW_STEPS = [1, 2, 4, 8, 20, 50]
DEFAULT_STEPS = 20
MORE_STEPS = 50
SAMPLERS = {"diffusion": sample_diffusion, "flow": sample_flow}
WORKED = {"x": [0.5, 0.5], "t01": 0.5, "label": 3, "scale": 3.0}
CHECK = {"label": 3, "scale": 2.0, "n_steps": 8, "n_points": 5}
MNIST_CREDIT = "MNIST by Yann LeCun, Corinna Cortes and Christopher Burges, CC BY-SA 3.0"


def net_weights(model: ConditionalNet) -> dict[str, np.ndarray]:
    out = {"label_embedding": model.label_embedding.weight.detach().numpy()}
    linears = [m for m in model.net if isinstance(m, torch.nn.Linear)]
    for i, linear in enumerate(linears, start=1):
        out[f"W{i}"] = linear.weight.detach().numpy()
        out[f"b{i}"] = linear.bias.detach().numpy()
    return out


def class_distance(points: np.ndarray, real: np.ndarray) -> float:
    """Average distance from each point to the nearest real code of its class and back."""
    d = np.linalg.norm(points[:, None, :] - real[None, :, :], axis=2)
    return float(d.min(axis=1).mean() + d.min(axis=0).mean()) / 2


def measure(
    models: dict, latents: np.ndarray, labels: np.ndarray, shown: np.ndarray, n_per_class: int
) -> dict:
    """Run both samplers for every class and guidance scale, and summarize what comes out.
    Hits are judged by the codes at ``shown``, the ones on the page's map, so that the table and
    the piece agree."""
    rng = make_rng(SEED + 1)
    reference = rng.choice(len(latents), size=min(N_REFERENCE, len(latents)), replace=False)
    ref_z, ref_y = latents[reference], labels[reference]
    start = rng.normal(size=(n_per_class, 2))
    real_spread = float(np.mean([ref_z[ref_y == c].std(axis=0).mean() for c in range(10)]))
    out: dict = {"scales": SCALES, "few_steps": FEW_STEPS, "real_spread": real_spread}
    # Real digits that are not on the map, judged the same way: the classes overlap.
    judge = (latents[shown], labels[shown])
    others = np.setdiff1d(reference, shown)
    found = nearest_labels(latents[others], *judge)
    out["real_hit_rate"] = float(
        np.mean([np.mean(found[labels[others] == c] == c) for c in range(10)])
    )
    for kind, sampler in SAMPLERS.items():
        predict = predictor(models[kind])
        hits, by_class, spread = [], [], []
        for scale in SCALES:
            ends = [sampler(predict, start, c, scale, DEFAULT_STEPS)[-1] for c in range(10)]
            hit = [np.mean(nearest_labels(ends[c], *judge) == c) for c in range(10)]
            hits.append(float(np.mean(hit)))
            by_class.append(hit)
            spread.append(float(np.mean([e.std(axis=0).mean() for e in ends])))
        # The strongest guidance again, with more and therefore shorter steps.
        ends = [sampler(predict, start, c, SCALES[-1], MORE_STEPS)[-1] for c in range(10)]
        patient = [np.mean(nearest_labels(ends[c], *judge) == c) for c in range(10)]
        distance, straightness = [], []
        for n_steps in FEW_STEPS:
            paths = [sampler(predict, start, c, 1.0, n_steps) for c in range(10)]
            per_class = [class_distance(paths[c][-1], ref_z[ref_y == c][:400]) for c in range(10)]
            distance.append(float(np.mean(per_class)))
            straightness.append(float(np.mean([path_straightness(p) for p in paths])))
        out[kind] = {
            "hit_rate": hits,
            "hit_rate_by_class": by_class,  # one row per scale, one column per digit
            "hit_rate_more_steps": float(np.mean(patient)),
            "hit_rate_more_steps_by_class": patient,
            "spread": spread,
            "distance_by_steps": distance,
            "straightness_by_steps": straightness,
        }
    return out


def worked_example(models: dict) -> dict:
    """The guidance formula on one point, with the numbers of the diffusion network."""
    predict = predictor(models["diffusion"])
    x = np.array([WORKED["x"]])
    unconditional = predict(x, WORKED["t01"], NO_LABEL)[0]
    conditional = predict(x, WORKED["t01"], WORKED["label"])[0]
    return {
        **WORKED,
        "unconditional": unconditional,
        "conditional": conditional,
        "difference": conditional - unconditional,
        "guided": guided(predict, x, WORKED["t01"], WORKED["label"], WORKED["scale"])[0],
    }


def check_runs(models: dict) -> dict:
    """Small runs with their inputs and outputs written down, to test the browser port."""
    start = make_rng(SEED + 2).normal(size=(CHECK["n_points"], 2))
    out: dict = {**CHECK, "start": start}
    for kind, sampler in SAMPLERS.items():
        predict = predictor(models[kind])
        out[kind] = {
            "conditional": predict(start, 0.5, CHECK["label"]),
            "unconditional": predict(start, 0.5, NO_LABEL),
            "end": sampler(predict, start, CHECK["label"], CHECK["scale"], CHECK["n_steps"])[-1],
        }
    with torch.no_grad():
        z = torch.tensor([[0.0, 0.0], [1.0, -1.0]])
        out["decoder"] = {"z": z.numpy(), "pixels": models["vae"].decode(z).numpy()}
    return out


def build(
    models: dict, latents: np.ndarray, labels: np.ndarray, n_per_class: int = N_PER_CLASS
) -> dict:
    rng = make_rng(SEED)
    shown = np.sort(rng.choice(len(latents), size=min(N_MAP, len(latents)), replace=False))
    nets = {}
    for kind in KINDS:
        for name, value in net_weights(models[kind]).items():
            nets[f"{kind}/{name}"] = value
    return {
        "decoder": decoder_weights(models["vae"]),
        "nets": nets,
        "latents": {
            "n": len(shown),
            "labels": labels[shown].astype(int),
            "z1": np.round(latents[shown, 0], 3),
            "z2": np.round(latents[shown, 1], 3),
            "class_centers": [latents[labels == c].mean(axis=0) for c in range(10)],
            "class_std": [latents[labels == c].std(axis=0) for c in range(10)],
            "credit": MNIST_CREDIT,
        },
        "guidance": {
            "T": T,
            "default_steps": DEFAULT_STEPS,
            "more_steps": MORE_STEPS,
            "n_per_class": n_per_class,
            **measure(models, latents, labels, shown, n_per_class),
            "worked": worked_example(models),
        },
        "check": check_runs(models),
    }


def write_all(payload: dict) -> None:
    write_tensors(LESSON, "decoder", payload["decoder"], seed=SEED)
    write_tensors(LESSON, "nets", payload["nets"], seed=SEED)
    write_json(LESSON, "latents", payload["latents"], seed=SEED)
    write_json(LESSON, "guidance", payload["guidance"], seed=SEED, digits=4)
    write_json(LESSON, "check", payload["check"], seed=SEED, digits=7)


def main() -> None:
    path = checkpoint_path()
    if path.exists():
        checkpoint = torch.load(path)
    else:
        print(f"No checkpoint at {path}: training first (about 4 minutes).")
        checkpoint = train_everything(*load_mnist())
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(checkpoint, path)
    models = load_models(checkpoint)
    latents = checkpoint["latents"].numpy()
    labels = checkpoint["labels"].numpy()
    payload = build(models, latents, labels)
    write_all(payload)

    g = payload["guidance"]
    print(f"wrote 7 files for {LESSON}")
    print(f"real codes of one class spread {g['real_spread']:.2f} (mean std)")
    print(f"real codes that pass the hit test: {g['real_hit_rate']:.1%}")
    print("guidance scale      " + "  ".join(f"{s:5.1f}" for s in g["scales"]))
    for kind in KINDS:
        print(f"{kind:>9} hit rate " + "  ".join(f"{h:5.0%}" for h in g[kind]["hit_rate"]))
        for scale, row in zip(g["scales"], g[kind]["hit_rate_by_class"], strict=True):
            print(f"{kind:>9} by digit, {scale:.1f}: " + "  ".join(f"{h:4.0%}" for h in row))
        print(f"{kind:>9} spread   " + "  ".join(f"{s:5.2f}" for s in g[kind]["spread"]))
    print("sampling steps      " + "  ".join(f"{s:5d}" for s in g["few_steps"]))
    for kind in KINDS:
        print(f"{kind:>9} distance " + "  ".join(f"{d:5.3f}" for d in g[kind]["distance_by_steps"]))
        print(
            f"{kind:>9} straight "
            + "  ".join(f"{d:5.3f}" for d in g[kind]["straightness_by_steps"])
        )
    print("worked example:", {k: np.round(v, 3).tolist() for k, v in g["worked"].items()})


if __name__ == "__main__":
    main()
