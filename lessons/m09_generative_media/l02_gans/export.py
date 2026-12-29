"""Export the data that the "GANs" page shows.

    uv run python -m lessons.m09_generative_media.l02_gans.export

Trains the same GAN four times from the same starting weights. Only the discriminator's
learning rate and penalty differ. Then repeats every setting, and one more, with four seeds.
About three minutes on a CPU with four cores. Writes to
web/public/data/m09_generative_media/l02_gans/:

* ``runs.json``: settings, losses and cloud coverage of each run, frame by frame, plus the
  real points and the paths of the tiny x*y game;
* ``points`` (.bin + .tensors.json): where 256 fixed noise vectors land at every frame of
  every run, as int16 (coordinate * 8000);
* ``heat`` (.bin + .tensors.json): the discriminator's P(real) on a 24 x 24 grid at every
  frame, as uint8 (probability * 255).
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import torch

from lessons.common.data import repo_root
from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l02_gans.gans import (
    MODE_STD,
    N_MODES,
    NOISE_DIM,
    generate,
    make_discriminator,
    make_generator,
    mode_centers,
    mode_report,
    probability_real,
    ring_of_gaussians,
    train_gan,
    xy_game,
)
from lessons.m09_generative_media.l02_gans.with_libraries import with_spectral_norm

LESSON = "m09_generative_media/l02_gans"
SEED = 0
STEPS = 6000
FRAME_EVERY = 30
N_POINTS = 256  # generated points followed through training
N_REPORT = 2000  # generated points used to measure coverage
GRID = 24
EXTENT = 1.4  # the page draws [-1.4, 1.4] on both axes
POINT_SCALE = 8000  # int16 = coordinate * 8000, so coordinates up to ±4.09 fit
LR_G = 1e-3
# One knob: how fast the discriminator learns compared with the generator.
PRESETS = [
    {"id": "slow_d", "label": "D learns 5x slower", "lr_d": 2e-4, "r1": 0.0},
    {"id": "equal", "label": "same speed", "lr_d": 1e-3, "r1": 0.0},
    {"id": "fast_d", "label": "D learns 3x faster", "lr_d": 3e-3, "r1": 0.0},
    {"id": "penalty", "label": "same speed, with a gradient penalty", "lr_d": 1e-3, "r1": 0.1},
]
# Only in the table over several seeds, not in the piece.
SPECTRAL = {
    "id": "spectral",
    "label": "same speed, with spectral norm",
    "lr_d": 1e-3,
    "r1": 0.0,
    "spectral": True,
}
SEEDS = (0, 1, 2, 3)


def data_dir() -> Path:
    """The committed copy of this lesson's data (not redirected by AIO_DATA_DIR)."""
    return repo_root() / "web" / "public" / "data" / LESSON


def grid_points() -> np.ndarray:
    """Centers of the GRID x GRID cells that cover the view, row by row from the top. (GRID², 2)."""
    centers = (np.arange(GRID) + 0.5) / GRID * 2 * EXTENT - EXTENT
    xx, yy = np.meshgrid(centers, centers[::-1])
    return np.stack([xx.ravel(), yy.ravel()], axis=1)


@contextmanager
def one_thread():
    """Run PyTorch on one CPU thread, so that four training runs can share four cores."""
    before = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield
    finally:
        torch.set_num_threads(before)


def run(preset: dict, seed: int = SEED, steps: int = STEPS) -> dict:
    """Train once and record a frame every FRAME_EVERY steps."""
    rng = seed_everything(seed)
    generator, discriminator = make_generator(), make_discriminator()
    if preset.get("spectral"):
        with_spectral_norm(discriminator)
    z_shown = rng.normal(size=(N_POINTS, NOISE_DIM))
    z_report = rng.normal(size=(N_REPORT, NOISE_DIM))
    grid = grid_points()
    frames: dict[str, list] = {
        "points": [], "heat": [], "covered": [], "on_target": [], "share": [], "d_loss": [], "g_loss": []
    }  # fmt: skip

    def record(step: int, history: dict[str, list[float]] | None) -> None:
        if step % FRAME_EVERY != 0:
            return
        frames["points"].append(generate(generator, z_shown))
        frames["heat"].append(probability_real(discriminator, grid).reshape(GRID, GRID))
        report = mode_report(generate(generator, z_report))
        frames["covered"].append(report["covered"])
        frames["on_target"].append(report["on_target"])
        frames["share"].append(report["share"])
        if history is not None:  # the mean loss since the previous frame
            frames["d_loss"].append(float(np.mean(history["d_loss"][-FRAME_EVERY:])))
            frames["g_loss"].append(float(np.mean(history["g_loss"][-FRAME_EVERY:])))

    record(0, None)
    with one_thread():
        train_gan(
            generator,
            discriminator,
            steps=steps,
            rng=rng,
            lr_g=LR_G,
            lr_d=preset["lr_d"],
            r1=preset["r1"],
            on_step=record,
        )
    return frames


def summary(job: tuple[dict, int, int]) -> dict:
    """One row of the table over seeds, small enough to send between processes."""
    preset, seed, steps = job
    frames = run(preset, seed, steps)
    return {
        "id": preset["id"],
        "seed": seed,
        "covered_end": frames["covered"][-1],
        "covered_max": max(frames["covered"]),
        "all_8": float(np.mean([c == N_MODES for c in frames["covered"]])),
        "on_target_end": frames["on_target"][-1],
    }


def over_seeds(
    steps: int, seeds: tuple[int, ...], processes: int, presets: list[dict] | None = None
) -> list[dict]:
    presets = presets or [*PRESETS, SPECTRAL]
    jobs = [(preset, seed, steps) for preset in presets for seed in seeds]
    if processes == 1:
        return [summary(job) for job in jobs]
    with ProcessPoolExecutor(processes, mp_context=get_context("spawn")) as pool:
        return list(pool.map(summary, jobs))


def build(
    steps: int = STEPS, seeds: tuple[int, ...] = SEEDS, processes: int = 1
) -> tuple[dict, dict, dict]:
    """Returns (runs.json payload, points tensors, heat tensors)."""
    runs, points, heat = [], {}, {}
    for preset in PRESETS:
        frames = run(preset, steps=steps)
        quantized = np.round(np.stack(frames["points"]) * POINT_SCALE)
        points[preset["id"]] = np.clip(quantized, -32767, 32767)  # (frames, N_POINTS, 2)
        heat[preset["id"]] = np.round(np.stack(frames["heat"]) * 255)  # (frames, GRID, GRID)
        runs.append(
            {
                **preset,
                "lr_g": LR_G,
                "covered": frames["covered"],
                "on_target": np.round(frames["on_target"], 3),
                "share": np.round(frames["share"], 3),
                "d_loss": np.round(frames["d_loss"], 4),  # one fewer than frames: none at step 0
                "g_loss": np.round(frames["g_loss"], 4),
            }
        )
    rng = seed_everything(SEED)
    payload = {
        "steps": steps,
        "frame_every": FRAME_EVERY,
        "n_frames": steps // FRAME_EVERY + 1,
        "n_points": N_POINTS,
        "grid": GRID,
        "extent": EXTENT,
        "point_scale": POINT_SCALE,
        "mode_centers": mode_centers(),
        "mode_std": MODE_STD,
        "real": np.round(ring_of_gaussians(400, rng), 4),
        "balance": {"d_loss": 2 * np.log(2), "g_loss": np.log(2)},
        "runs": runs,
        "seeds": over_seeds(steps, seeds, processes),
        "xy_game": {
            "start": [1.0, 1.0],
            "lr": 0.5,
            "worked": xy_game(1.0, 1.0, lr=0.5, steps=4),
            "simultaneous": xy_game(1.0, 1.0, lr=0.2, steps=40),
            "alternating": xy_game(1.0, 1.0, lr=0.2, steps=40, alternating=True),
            "penalized": xy_game(1.0, 1.0, lr=0.2, steps=40, penalty=1.0),
            "alternating_penalized": xy_game(
                1.0, 1.0, lr=0.2, steps=40, alternating=True, penalty=1.0
            ),
            "path_lr": 0.2,
        },
    }
    return payload, points, heat


def main(steps: int = STEPS, seeds: tuple[int, ...] = SEEDS, processes: int = 4) -> None:
    payload, points, heat = build(steps, seeds, processes)
    write_json(LESSON, "runs", payload, seed=SEED)
    write_tensors(LESSON, "points", points, dtype="int16", seed=SEED)
    write_tensors(LESSON, "heat", heat, dtype="uint8", seed=SEED)
    print(f"wrote 5 files for {LESSON}")
    for r in payload["runs"]:
        covered = r["covered"]
        print(
            f"  {r['label']:>20} (lr_d {r['lr_d']}): clouds covered at the end {covered[-1]} of 8, "
            f"frames with all 8 covered {sum(c == 8 for c in covered)} of {len(covered)}, "
            f"on a cloud at the end {r['on_target'][-1]:.0%}"
        )
    for row in payload["seeds"]:
        print(
            f"  {row['id']:>9} seed {row['seed']}: end {row['covered_end']} of 8, best "
            f"{row['covered_max']}, all 8 in {row['all_8']:.0%} of frames, "
            f"on a cloud {row['on_target_end']:.0%}"
        )


if __name__ == "__main__":
    main()
