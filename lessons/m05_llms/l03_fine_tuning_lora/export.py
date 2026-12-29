"""Export the data that the "Fine-tuning and LoRA" page shows.

    uv run python -m lessons.m05_llms.l03_fine_tuning_lora.export

Reads the cached results of ``train.py`` (and runs the experiment first if they are missing,
about 12 minutes on 4 CPU cores) and writes ``lora.json`` to
web/public/data/m05_llms/l03_fine_tuning_lora/. Running it twice gives identical files.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.m05_llms.l03_fine_tuning_lora import distill, train
from lessons.m05_llms.l03_fine_tuning_lora.fine_tuning_lora import (
    SMALL_A,
    SMALL_B,
    SMALL_W0,
    SMALL_X,
    lora_param_count,
    low_rank_approximation,
    low_rank_update,
)

LESSON = "m05_llms/l03_fine_tuning_lora"
SEED = train.SEED
LLM_WIDTH = 4096  # the width of the attention matrices of a 7B-parameter LLM
LLM_RANKS = (1, 4, 8, 16, 64)


def energy_by_rank(singular_values: np.ndarray, ranks) -> list[dict]:
    """Share of a matrix (squared Frobenius norm) that its best rank-r approximation keeps."""
    squared = np.asarray(singular_values, dtype=float) ** 2
    total = squared.sum()
    return [{"rank": int(r), "share": float(squared[:r].sum() / total)} for r in ranks]


def small_example() -> dict:
    """The 4 by 4 example of the page, every intermediate result included."""
    delta = low_rank_update(SMALL_B, SMALL_A)
    return {
        "W0": SMALL_W0,
        "B": SMALL_B,
        "A": SMALL_A,
        "delta": delta,
        "x": SMALL_X,
        "Ax": SMALL_A @ SMALL_X,
        "BAx": SMALL_B @ (SMALL_A @ SMALL_X),
        "W0x": SMALL_W0 @ SMALL_X,
        "Wx": (SMALL_W0 + delta) @ SMALL_X,
        "full_params": SMALL_W0.size,
        "lora_params": lora_param_count(4, 4, 1),
    }


def _run(key: str, run: dict) -> dict:
    """One row of the comparison, as the page reads it."""
    out = {
        "id": key,
        "rank": run["rank"],
        "targets": run["targets"],
        "trainable_params": run["trainable_params"],
        "trainable_percent": run["trainable_percent"],
        "loss_new": run["final_loss_new"],
        "loss_old": run["final_loss_old"],
        "upper_rate": run["upper_rate"],
        "sample": run["sample"],
        "curve": run["loss_curve"],
    }
    for name in ("A", "B", "delta", "singular_values", "loss_old_without_adapter"):
        if name in run:
            out[name] = run[name]
    if "delta_norms" in run:
        out["delta_norms"] = run["delta_norms"]
    return out


def build(results: dict) -> dict:
    """Everything the page needs. Separate from writing, so tests can call it."""
    runs = results["runs"]
    full_delta = np.asarray(runs["full"]["delta"], dtype=float)
    full_sv = np.asarray(runs["full"]["singular_values"], dtype=float)
    return {
        "config": {
            "n_params": results["n_params"],
            "n_layer": train.N_LAYER,
            "n_head": train.N_HEAD,
            "d_model": train.D_MODEL,
            "block_size": train.BLOCK_SIZE,
            "pretrain_steps": train.PRETRAIN_STEPS,
            "finetune_steps": train.FINETUNE_STEPS,
            "batch_size": train.BATCH_SIZE,
            "lora_lr": train.LORA_LR,
            "full_lr": train.FULL_LR,
            "alpha": train.ALPHA,
            "ranks": list(train.RANKS),
            "target_sets": {name: list(t) for name, t in train.TARGET_SETS.items()},
            "shown_layer": train.SHOWN_LAYER,
            "prompt": train.PROMPT,
            "temperature": train.SAMPLE_TEMPERATURE,
        },
        "pretrain_curve": results["pretrain_curve"],
        "W0": results["W0"],
        "base": _run("base", runs["base"]),
        "full": _run("full", runs["full"]),
        "lora": {
            name: [_run(f"{name}_r{r}", runs[f"{name}_r{r}"]) for r in train.RANKS]
            for name in train.TARGET_SETS
        },
        # How much of the change that full fine-tuning made to the shown matrix a rank-r matrix
        # could hold, and how far the best rank-r copy is from it.
        "full_delta_energy": energy_by_rank(full_sv, (1, 2, 4, 8, 16, 32, 64)),
        "full_delta_rank4_error": float(
            np.linalg.norm(full_delta - low_rank_approximation(full_delta, 4))
            / np.linalg.norm(full_delta)
        ),
        "small_example": small_example(),
        "llm_matrix": {
            "d": LLM_WIDTH,
            "full_params": LLM_WIDTH * LLM_WIDTH,
            "rows": [
                {"rank": r, "params": lora_param_count(LLM_WIDTH, LLM_WIDTH, r)} for r in LLM_RANKS
            ],
        },
    }


def main() -> None:
    path = write_json(LESSON, "lora", build(train.load_results()), seed=SEED, digits=4)
    print(f"wrote {path}")
    path = write_json(LESSON, "distill", distill.load_or_run(), seed=SEED, digits=4)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
