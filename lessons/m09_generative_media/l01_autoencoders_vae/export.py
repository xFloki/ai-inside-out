"""Export the data that the "Autoencoders and VAEs" page shows.

    uv run python -m lessons.m09_generative_media.l01_autoencoders_vae.export

Reads the checkpoint written by ``train.py`` (and runs the training first if there is none),
then writes to web/public/data/m09_generative_media/l01_autoencoders_vae/:

* ``decoder_vae`` and ``decoder_ae`` (.bin + .tensors.json): the two decoders, which the
  page runs in the browser;
* ``latents.json``: where 2,000 test digits land in each latent space;
* ``examples.json``: one test digit per class with its codes, the numbers of the worked
  example, and what sampling from a standard normal reaches in each latent space;
* ``training.json``: the loss of both models after every epoch;
* ``decoder_check.json``: a few decoded images, which the browser code is tested against.

MNIST is by Yann LeCun, Corinna Cortes and Christopher Burges (CC BY-SA 3.0).
"""

from __future__ import annotations

import numpy as np
import torch
from sklearn.neighbors import KDTree

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import make_rng
from lessons.m09_generative_media.l01_autoencoders_vae.train import (
    checkpoint_path,
    load_mnist,
    load_models,
    train_both,
)
from lessons.m09_generative_media.l01_autoencoders_vae.vae import (
    VAE,
    decode_numpy,
    decoder_weights,
    kl_divergence,
    reconstruction_loss,
    reparameterize,
)

LESSON = "m09_generative_media/l01_autoencoders_vae"
SEED = 0
N_MAP = 2000  # test digits drawn on the latent map
CLOSE = 0.15  # a sample is "covered" if a training digit was encoded at most this far away
N_PRIOR = 10_000  # standard normal samples used to measure what sampling reaches
EXAMPLE_EPS = [
    1.0,
    -0.5,
]  # the noise of the worked example, fixed so the page can show the arithmetic
CHECK_Z = [[0.0, 0.0], [1.5, -0.5], [-2.0, 1.0]]
MNIST_CREDIT = "MNIST by Yann LeCun, Corinna Cortes and Christopher Burges, CC BY-SA 3.0"


def encode_all(models: dict[str, VAE], images: np.ndarray) -> dict[str, dict[str, np.ndarray]]:
    """Codes of every image under both models: mu (and sigma for the VAE)."""
    x = torch.from_numpy(images)
    out = {}
    with torch.no_grad():
        for name, model in models.items():
            mu, log_var = model.encode(x)
            out[name] = {"mu": mu.numpy(), "sigma": torch.exp(0.5 * log_var).numpy()}
    return out


def nearest_label_share(codes: np.ndarray, labels: np.ndarray, points: np.ndarray) -> list[float]:
    """For each point, the label of the nearest code. Returns the share of each label 0..9."""
    nearest = np.empty(len(points), dtype=np.int64)
    for start in range(0, len(points), 500):  # in chunks, to keep the distance matrix small
        chunk = points[start : start + 500]
        d2 = ((chunk[:, None, :] - codes[None, :, :]) ** 2).sum(axis=2)  # (chunk, n_codes)
        nearest[start : start + 500] = d2.argmin(axis=1)
    return (np.bincount(labels[nearest], minlength=10) / len(points)).tolist()


def typical_codes(codes: np.ndarray, labels: np.ndarray, k: int = 50) -> np.ndarray:
    """One real code per digit, from the part of the map where that digit is at home.

    It is the code whose ``k`` nearest codes agree most with its label; ties go to the one closest
    to the class average. The average itself is no good: 2s surround the 6s, so theirs is a 6.
    """
    _, neighbors = KDTree(codes).query(codes, k=k)
    agreement = (labels[neighbors] == labels[:, None]).mean(axis=1)
    out = []
    for c in range(10):
        members = np.flatnonzero(labels == c)
        from_average = np.linalg.norm(codes[members] - codes[members].mean(axis=0), axis=1)
        out.append(codes[members[np.lexsort((from_average, -agreement[members]))[0]]])
    return np.stack(out)


def build(
    models: dict[str, VAE], images: np.ndarray, labels: np.ndarray, train_images: np.ndarray
) -> dict[str, dict]:
    """Everything the page needs, as one dict per output file. ``images`` are held-out digits."""
    rng = make_rng(SEED)
    codes = encode_all(models, images)
    weights = {name: decoder_weights(model) for name, model in models.items()}
    x = torch.from_numpy(images)

    # Where the digits land.
    shown = np.sort(rng.choice(len(images), size=min(N_MAP, len(images)), replace=False))
    latents = {"n": len(shown), "labels": labels[shown].astype(int), "credit": MNIST_CREDIT}
    for name in models:
        mu = codes[name]["mu"]
        latents[name] = {
            "z1": np.round(mu[shown, 0], 3),
            "z2": np.round(mu[shown, 1], 3),
            "mean": mu.mean(axis=0),
            "std": mu.std(axis=0),
            "min": mu.min(axis=0),
            "max": mu.max(axis=0),
            "class_centers": [mu[labels == c].mean(axis=0) for c in range(10)],
            "typical": typical_codes(mu, labels),
        }
    latents["vae"]["mean_sigma"] = codes["vae"]["sigma"].mean(axis=0)

    # Where the training digits land: the only codes the decoder has learned from.
    train_codes = encode_all(models, train_images)

    # One example per class, with per-example losses.
    first_of_class = [int(np.flatnonzero(labels == c)[0]) for c in range(10)]
    with torch.no_grad():
        recon = {
            name: reconstruction_loss(model.decode(model.encode(x)[0]), x).numpy()
            for name, model in models.items()
        }
        mu_t, log_var_t = models["vae"].encode(x)
        kl = kl_divergence(mu_t, log_var_t).numpy()
        # The VAE as it is trained: decoding a noisy z instead of the center mu.
        eps = torch.from_numpy(make_rng(SEED + 1).normal(size=mu_t.shape).astype(np.float32))
        z = mu_t + torch.exp(0.5 * log_var_t) * eps
        recon_with_noise = reconstruction_loss(models["vae"].decode(z), x).numpy()
    digits = []
    for i in first_of_class:
        digits.append(
            {
                "index": i,
                "label": int(labels[i]),
                "pixels": np.round(images[i] * 255).astype(int),
                "ae": {"z": codes["ae"]["mu"][i], "recon": recon["ae"][i]},
                "vae": {
                    "mu": codes["vae"]["mu"][i],
                    "sigma": codes["vae"]["sigma"][i],
                    "kl": kl[i],
                    "recon": recon["vae"][i],
                },
            }
        )

    # The worked example of the page: the first held-out digit, with a fixed eps.
    with torch.no_grad():
        z = reparameterize(mu_t[:1], log_var_t[:1], torch.tensor([EXAMPLE_EPS]))
    worked = {
        "index": 0,
        "label": int(labels[0]),
        "mu": codes["vae"]["mu"][0],
        "sigma": codes["vae"]["sigma"][0],
        "eps": EXAMPLE_EPS,
        "z": z[0].numpy(),
        "kl_per_dim": 0.5
        * (
            codes["vae"]["mu"][0] ** 2
            + codes["vae"]["sigma"][0] ** 2
            - 1
            - 2 * np.log(codes["vae"]["sigma"][0])
        ),
        "kl": kl[0],
        "recon": recon["vae"][0],
    }

    # What does z ~ N(0, I) reach in each latent space?
    prior = rng.normal(size=(N_PRIOR, 2)).astype(np.float32)
    prior_reach = {
        "n_samples": N_PRIOR,
        "close": CLOSE,
        "covered": {
            name: float((KDTree(train_codes[name]["mu"]).query(prior)[0] <= CLOSE).mean())
            for name in models
        },
        "test_share": (np.bincount(labels, minlength=10) / len(labels)).tolist(),
        **{name: nearest_label_share(codes[name]["mu"], labels, prior) for name in models},
    }

    examples = {
        "digits": digits,
        "worked": worked,
        "prior_reach": prior_reach,
        "mean_recon": {name: float(recon[name].mean()) for name in models},
        "mean_recon_with_noise": float(recon_with_noise.mean()),
        "mean_kl": float(kl.mean()),
        "credit": MNIST_CREDIT,
    }

    check_z = np.array(CHECK_Z, dtype=np.float32)
    check = {
        "z": check_z,
        **{name: decode_numpy(weights[name], check_z) for name in models},
    }
    return {
        "weights": weights,
        "latents": latents,
        "examples": examples,
        "check": check,
    }


def write_all(payload: dict[str, dict], histories: dict[str, list]) -> None:
    for name, weights in payload["weights"].items():
        write_tensors(LESSON, f"decoder_{name}", weights, seed=SEED)
    write_json(LESSON, "latents", payload["latents"], seed=SEED)
    write_json(LESSON, "examples", payload["examples"], seed=SEED, digits=4)
    write_json(LESSON, "training", histories, seed=SEED, digits=5)
    write_json(LESSON, "decoder_check", payload["check"], seed=SEED, digits=6)


def main() -> None:
    data = load_mnist()
    path = checkpoint_path()
    if path.exists():
        checkpoint = torch.load(path)
    else:
        print(f"No checkpoint at {path}: training first (about 4 minutes).")
        checkpoint = train_both(data["x_train"])
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(checkpoint, path)
    models = load_models(checkpoint)
    payload = build(models, data["x_test"], data["y_test"], data["x_train"])
    write_all(payload, {name: checkpoint[name]["history"] for name in models})

    worked = payload["examples"]["worked"]
    print(f"wrote 8 files for {LESSON}")
    print(
        f"worked example: a {worked['label']}, mu {np.round(worked['mu'], 3)}, "
        f"sigma {np.round(worked['sigma'], 3)}, z {np.round(worked['z'], 3)}, KL {worked['kl']:.3f}"
    )
    ex = payload["examples"]
    print("mean test loss:", ex["mean_recon"], "with noise", ex["mean_recon_with_noise"])
    print("samples close to a training code:", ex["prior_reach"]["covered"])
    for name in models:
        stats = payload["latents"][name]
        share = payload["examples"]["prior_reach"][name]
        print(
            f"{name:>3}: codes std {np.round(stats['std'], 2)}, min {np.round(stats['min'], 1)}, "
            f"max {np.round(stats['max'], 1)}; N(0, I) reaches "
            + " ".join(f"{s:.0%}" for s in share)
        )


if __name__ == "__main__":
    main()
