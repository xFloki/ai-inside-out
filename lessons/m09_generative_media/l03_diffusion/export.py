"""Export the data that the "Diffusion" page shows.

    uv run python -m lessons.m09_generative_media.l03_diffusion.export

Reads the checkpoint written by ``train.py`` (and runs the training first if there is none),
then writes to web/public/data/m09_generative_media/l03_diffusion/:

* ``denoisers`` (.bin + .tensors.json): the weights of the six networks, which the page
  runs in the browser;
* ``shapes.json``: 1,500 data points of each shape;
* ``schedules.json``: beta and alpha_bar of both schedules, the loss curves, how close the
  samples get to the data for several numbers of sampling steps, and the worked example;
* ``check.json``: one small sampling run with all of its random numbers, which the browser
  code is tested against.
"""

from __future__ import annotations

import numpy as np
import torch

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import make_rng
from lessons.m09_generative_media.l03_diffusion.diffusion import (
    SHAPES,
    Denoiser,
    T,
    alpha_bars,
    cloud_distance,
    p_sample_step,
    predictor,
    q_sample,
    respace,
    sample,
    shape_points,
)
from lessons.m09_generative_media.l03_diffusion.train import (
    SCHEDULES,
    checkpoint_path,
    load_model,
    train_all,
)

LESSON = "m09_generative_media/l03_diffusion"
SEED = 0
N_SHOWN = 1500  # data points of each shape drawn on the page
N_QUALITY = 1000  # samples used to measure quality
SAMPLING_STEPS = [5, 10, 25, 50, 200]
LOSS_POINTS = 100  # the loss curve is averaged down to this many points
CHECK_POINTS = 6
CHECK_STEPS = 10
# The worked example of the page: one clean point, one noise vector, one step.
WORKED = {"x0": [-0.55, 0.7], "eps": [1.0, -0.5], "t": 50}
WORKED_OTHER_STEPS = [10, 150]  # the same point and noise at a low and a high noise level


def weights_of(model: Denoiser) -> dict[str, np.ndarray]:
    linears = [m for m in model.net if isinstance(m, torch.nn.Linear)]
    out = {}
    for i, linear in enumerate(linears, start=1):
        out[f"W{i}"] = linear.weight.detach().numpy()
        out[f"b{i}"] = linear.bias.detach().numpy()
    return out


def quality(model: Denoiser, shape: str, alpha_bar: np.ndarray, n: int = N_QUALITY) -> dict:
    """Distance between ``n`` samples and fresh data for several numbers of sampling steps."""
    rng = make_rng(SEED + 1)
    reference = shape_points(shape, n, rng)
    other = shape_points(shape, n, rng)
    x_T = rng.normal(size=(n, 2))
    distances = []
    for n_steps in SAMPLING_STEPS:
        trajectory = sample(predictor(model), x_T, alpha_bar, make_rng(SEED + 2), n_steps)
        distances.append(cloud_distance(trajectory[-1], reference))
    return {
        "steps": SAMPLING_STEPS,
        "distance": distances,
        "noise": cloud_distance(x_T, reference),  # where sampling starts
        "data": cloud_distance(other, reference),  # the best any sampler could do
    }


def worked_example(model: Denoiser, alpha_bar: np.ndarray, betas: np.ndarray, t: int) -> dict:
    """One point of the letter A pushed to step ``t``, and what the network says about it."""
    x0, eps = np.array([WORKED["x0"]]), np.array([WORKED["eps"]])
    x_t = q_sample(x0, np.array([t]), eps, alpha_bar)
    eps_pred = predictor(model)(x_t, t / T)
    x_prev_mean = p_sample_step(x_t, eps_pred, np.zeros((1, 2)), betas[t], alpha_bar[t])
    x0_guess = (x_t - np.sqrt(1 - alpha_bar[t]) * eps_pred) / np.sqrt(alpha_bar[t])
    return {
        "x0": WORKED["x0"],
        "eps": WORKED["eps"],
        "t": t,
        "signal": np.sqrt(alpha_bar[t]),
        "noise": np.sqrt(1 - alpha_bar[t]),
        "beta": betas[t],
        "x_t": x_t[0],
        "eps_pred": eps_pred[0],
        "x_prev_mean": x_prev_mean[0],
        "x0_guess": x0_guess[0],
    }


def check_run(model: Denoiser, alpha_bar: np.ndarray) -> dict:
    """A tiny sampling run with every random number written down, to test the browser port."""
    rng = make_rng(SEED + 3)
    x_T = rng.normal(size=(CHECK_POINTS, 2))
    steps, betas = respace(alpha_bar, CHECK_STEPS)
    predict = predictor(model)
    x, z_all, eps_first = x_T, [], None
    for i, t in enumerate(steps):
        eps_pred = predict(x, t / T)
        if eps_first is None:
            eps_first = eps_pred
        z = np.zeros_like(x) if i == len(steps) - 1 else rng.normal(size=x.shape)
        z_all.append(z)
        x = p_sample_step(x, eps_pred, z, betas[i], alpha_bar[t])
    return {
        "model": "letters_linear",
        "sampling_steps": CHECK_STEPS,
        "steps": steps,
        "betas": betas,
        "x_T": x_T,
        "z": np.stack(z_all),
        "eps_first": eps_first,
        "x_0": x,
    }


def build(checkpoint: dict, n_quality: int = N_QUALITY) -> dict[str, dict]:
    weights, curves, qualities = {}, {}, {}
    schedules = {}
    for name, make_betas in SCHEDULES.items():
        betas = make_betas()
        schedules[name] = {"betas": betas, "alpha_bar": alpha_bars(betas)}
    for shape in SHAPES:
        for schedule in SCHEDULES:
            key = f"{shape}_{schedule}"
            model = load_model(checkpoint, shape, schedule)
            for tensor_name, value in weights_of(model).items():
                weights[f"{key}/{tensor_name}"] = value
            losses = np.array(checkpoint[key]["losses"])
            curves[key] = losses.reshape(LOSS_POINTS, -1).mean(axis=1)  # mean of each stretch
            qualities[key] = quality(model, shape, schedules[schedule]["alpha_bar"], n_quality)

    linear = schedules["linear"]
    letters = load_model(checkpoint, "letters", "linear")
    rng = make_rng(SEED)
    return {
        "weights": weights,
        "shapes": {shape: shape_points(shape, N_SHOWN, rng) for shape in SHAPES},
        "schedules": {
            "T": T,
            "schedules": schedules,
            "train_steps": len(checkpoint["letters_linear"]["losses"]),
            "loss_every": len(checkpoint["letters_linear"]["losses"]) // LOSS_POINTS,
            "loss": curves,
            "quality": qualities,
            "worked": worked_example(letters, linear["alpha_bar"], linear["betas"], WORKED["t"]),
            "worked_other": [
                worked_example(letters, linear["alpha_bar"], linear["betas"], t)
                for t in WORKED_OTHER_STEPS
            ],
        },
        "check": check_run(letters, linear["alpha_bar"]),
    }


def write_all(payload: dict[str, dict]) -> None:
    write_tensors(LESSON, "denoisers", payload["weights"], seed=SEED)
    write_json(LESSON, "shapes", payload["shapes"], seed=SEED, digits=4)
    write_json(LESSON, "schedules", payload["schedules"], seed=SEED, digits=5)
    write_json(LESSON, "check", payload["check"], seed=SEED, digits=8)


def main() -> None:
    torch.set_num_threads(1)
    path = checkpoint_path()
    if path.exists():
        checkpoint = torch.load(path)
    else:
        print(f"No checkpoint at {path}: training first (about 3 minutes).")
        checkpoint = train_all()
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(checkpoint, path)
    payload = build(checkpoint)
    write_all(payload)
    print(f"wrote 5 files for {LESSON}")
    print("distance from samples to data, by number of sampling steps", SAMPLING_STEPS)
    for key, q in payload["schedules"]["quality"].items():
        row = "  ".join(f"{d:.3f}" for d in q["distance"])
        print(f"  {key:>16}: {row}   (noise {q['noise']:.3f}, data {q['data']:.3f})")
    for w in [payload["schedules"]["worked"], *payload["schedules"]["worked_other"]]:
        print("worked example:", {k: np.round(v, 3).tolist() for k, v in w.items()})


if __name__ == "__main__":
    main()
