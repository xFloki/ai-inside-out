"""Tests for m09_generative_media/l01_autoencoders_vae. Fast and offline: see lessons/AGENTS.md.

Training on MNIST needs a download, so these tests train on the 8 x 8 digits that ship with
scikit-learn and check the committed MNIST export against the code.
"""

from __future__ import annotations

import json

import numpy as np
import pytest
import torch

from lessons.common.data import repo_root
from lessons.common.export import export_dir, read_json, read_tensors
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l01_autoencoders_vae import export
from lessons.m09_generative_media.l01_autoencoders_vae.train import load_models, train_both
from lessons.m09_generative_media.l01_autoencoders_vae.vae import (
    VAE,
    decode_numpy,
    decoder_weights,
    kl_divergence,
    load_small_digits,
    reconstruction_loss,
    reparameterize,
    train,
    vae_loss,
)
from lessons.m09_generative_media.l01_autoencoders_vae.with_libraries import (
    kl_with_torch_distributions,
)

COMMITTED = repo_root() / "web" / "public" / "data" / export.LESSON


def test_reparameterize_by_hand():
    mu = torch.tensor([[0.5, -1.0]])
    log_var = torch.log(torch.tensor([[0.25, 4.0]]))  # sigma = 0.5 and 2
    eps = torch.tensor([[1.0, -0.5]])
    # z = mu + sigma * eps = (0.5 + 0.5 * 1, -1 + 2 * -0.5)
    np.testing.assert_allclose(reparameterize(mu, log_var, eps).numpy(), [[1.0, -2.0]], atol=1e-6)


def test_kl_by_hand_and_zero_at_the_prior():
    # One dimension with mu = 1, sigma = 0.5: 0.5 * (1 + 0.25 - 1 - ln 0.25) = 0.8181
    mu = torch.tensor([[1.0, 0.0]])
    log_var = torch.log(torch.tensor([[0.25, 1.0]]))
    assert kl_divergence(mu, log_var).item() == pytest.approx(0.8181, abs=1e-4)
    # A code that already is N(0, 1) costs nothing.
    assert kl_divergence(torch.zeros(3, 2), torch.zeros(3, 2)).abs().max().item() == 0.0


def test_kl_matches_torch_distributions():
    rng = seed_everything(0)
    mu = torch.from_numpy(rng.normal(size=(16, 2)).astype(np.float32))
    log_var = torch.from_numpy(rng.normal(size=(16, 2)).astype(np.float32))
    np.testing.assert_allclose(
        kl_divergence(mu, log_var).numpy(),
        kl_with_torch_distributions(mu, log_var).numpy(),
        rtol=1e-5,
    )


def test_reconstruction_loss_by_hand():
    # Two pixels: target 1 predicted 0.8, target 0 predicted 0.1. -ln 0.8 - ln 0.9 = 0.3285
    logits = torch.logit(torch.tensor([[0.8, 0.1]]))
    x = torch.tensor([[1.0, 0.0]])
    assert reconstruction_loss(logits, x).item() == pytest.approx(0.3285, abs=1e-4)


def test_shapes_and_loss_parts():
    seed_everything(0)
    model = VAE(n_pixels=64)
    x = torch.rand(5, 64)
    logits, mu, log_var = model(x)
    assert logits.shape == (5, 64)
    assert mu.shape == log_var.shape == (5, 2)
    loss, recon, kl = vae_loss(logits, x, mu, log_var)
    assert loss.item() == pytest.approx(recon.item() + kl.item())


@pytest.fixture(scope="module")
def small_models() -> tuple[dict, np.ndarray, np.ndarray]:
    images, labels = load_small_digits()
    checkpoint = train_both(images, epochs=30, log=False)
    return checkpoint, images, labels


def test_training_lowers_the_reconstruction_loss(small_models):
    checkpoint, _, _ = small_models
    for name in ("ae", "vae"):
        history = checkpoint[name]["history"]
        assert history[-1]["recon"] < 0.8 * history[0]["recon"]
    assert checkpoint["ae"]["history"][-1]["kl"] == 0.0  # the plain autoencoder has no KL term
    assert checkpoint["vae"]["history"][-1]["kl"] > 0.5


def test_plain_autoencoder_is_deterministic_and_vae_is_not(small_models):
    checkpoint, images, _ = small_models
    models = load_models(checkpoint, n_pixels=64)
    x = torch.from_numpy(images[:4])
    with torch.no_grad():
        assert torch.equal(models["ae"](x)[0], models["ae"](x)[0])
        assert not torch.equal(models["vae"](x)[0], models["vae"](x)[0])  # fresh eps every call


def test_numpy_decoder_matches_pytorch(small_models):
    checkpoint, _, _ = small_models
    model = load_models(checkpoint, n_pixels=64)["vae"]
    z = np.array([[0.0, 0.0], [1.5, -0.5], [-2.0, 1.0]], dtype=np.float32)
    with torch.no_grad():
        expected = torch.sigmoid(model.decode(torch.from_numpy(z))).numpy()
    np.testing.assert_allclose(decode_numpy(decoder_weights(model), z), expected, atol=1e-5)


def test_training_is_reproducible():
    images, _ = load_small_digits()
    runs = []
    for _ in range(2):
        seed_everything(0)
        model = VAE(n_pixels=64)
        runs.append(train(model, images[:256], epochs=2, seed=0))
    assert runs[0] == runs[1]


def test_export_is_reproducible(small_models, tmp_data_dir):
    checkpoint, images, labels = small_models
    models = load_models(checkpoint, n_pixels=64)
    histories = {name: checkpoint[name]["history"] for name in models}
    export.write_all(export.build(models, images, labels, images), histories)
    files = sorted(export_dir(export.LESSON).iterdir())
    first = [f.read_bytes() for f in files]
    export.write_all(export.build(models, images, labels, images), histories)
    assert [f.read_bytes() for f in files] == first
    assert len(read_json(export.LESSON, "latents")["labels"]) == 1797
    assert read_tensors(export.LESSON, "decoder_vae")["W3"].shape == (64, 256)


# ------------------------------------------------- the committed MNIST export


def committed(name: str) -> dict:
    return json.loads((COMMITTED / f"{name}.json").read_text(encoding="utf-8"))["data"]


def committed_weights(name: str) -> dict[str, np.ndarray]:
    manifest = json.loads((COMMITTED / f"decoder_{name}.tensors.json").read_text(encoding="utf-8"))
    blob = (COMMITTED / manifest["file"]).read_bytes()
    return {
        key: np.frombuffer(blob, dtype="<f4", count=int(np.prod(t["shape"])), offset=t["offset"])
        .reshape(t["shape"])
        for key, t in manifest["tensors"].items()
    }  # fmt: skip


def test_committed_decoders_reproduce_the_check_images():
    check = committed("decoder_check")
    z = np.array(check["z"], dtype=np.float32)
    for name in ("ae", "vae"):
        weights = committed_weights(name)
        assert weights["W1"].shape == (128, 2)
        assert weights["W3"].shape == (784, 256)
        np.testing.assert_allclose(decode_numpy(weights, z), np.array(check[name]), atol=1e-5)


def test_committed_worked_example_adds_up():
    worked = committed("examples")["worked"]
    mu, sigma, eps = (np.array(worked[k]) for k in ("mu", "sigma", "eps"))
    np.testing.assert_allclose(mu + sigma * eps, worked["z"], atol=2e-3)
    per_dim = 0.5 * (mu**2 + sigma**2 - 1 - 2 * np.log(sigma))
    np.testing.assert_allclose(per_dim, worked["kl_per_dim"], rtol=2e-2)
    assert sum(worked["kl_per_dim"]) == pytest.approx(worked["kl"], rel=1e-3)


def test_committed_latent_spaces_show_what_the_page_says():
    latents, examples = committed("latents"), committed("examples")
    # The VAE's codes look like a standard normal; the plain autoencoder's do not.
    assert np.allclose(latents["vae"]["std"], 1.0, atol=0.15)
    assert np.allclose(latents["vae"]["mean"], 0.0, atol=0.2)
    assert max(latents["ae"]["std"]) > 3.0
    # Sampling z ~ N(0, I) reaches every digit in the VAE and misses some in the autoencoder.
    reach = examples["prior_reach"]
    assert min(reach["vae"]) > 0.05
    assert min(reach["ae"]) < 0.01
    # Both decoders know the middle of their map: the autoencoder's fault is which digits are there.
    assert min(reach["covered"].values()) > 0.99
    # The price of the tidy latent space: a slightly worse reconstruction.
    recon = examples["mean_recon"]
    assert examples["mean_recon_with_noise"] > recon["vae"] > recon["ae"]
