"""Scaling laws, measured: for a fixed compute budget, how large should the model be?

    uv run python -m lessons.m05_llms.l02_scaling.scaling

About 20 minutes on 4 CPU cores. Seven models from 6 thousand to 1.3 million parameters are each
trained once per compute budget, 25 runs in all: a run that would need more than 30,000 steps is
skipped (the two smallest models at the largest budget, the smallest one at the next). Compute is counted the usual way, 6 floating-point
operations per parameter per token read (2 for the forward pass, 4 for the backward pass), so
for a fixed budget a model twice as large reads half as many tokens. The results are cached in
``.cache/m05_llms/l02_scaling/scaling.json``; ``export.py`` copies them for the page.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from lessons.common.data import cache_dir, tiny_shakespeare
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l02_scaling.gpt import GPT, GPTConfig
from lessons.m05_llms.l02_scaling.training import (
    CharTokenizer,
    TrainConfig,
    estimate_loss,
    split_data,
    train,
)

# (layers, width). Four heads everywhere, a context of 64 characters, as in the main run.
SHAPES = ((1, 16), (1, 32), (2, 48), (3, 64), (3, 96), (4, 128), (4, 160))
BUDGETS = (3e11, 1e12, 3e12, 1e13)  # floating-point operations per run
FIT_BUDGETS = BUDGETS[:-1]  # the law is fitted on these, and tested on the largest
BATCH, BLOCK = 32, 64
MAX_STEPS = 30_000  # beyond this a run takes too long on a CPU, and it is far from the best size
SEED = 0


def cache_path() -> Path:
    return cache_dir() / "m05_llms" / "l02_scaling" / "scaling.json"


# region: compute
def training_flops(n_params: int, n_tokens: int) -> float:
    """Compute of one training run: about 6 operations per parameter per token."""
    return 6.0 * n_params * n_tokens


def steps_for_budget(n_params: int, budget: float, tokens_per_step: int = BATCH * BLOCK) -> int:
    """How many steps a model of ``n_params`` can take before it spends ``budget``."""
    return max(1, round(budget / (6.0 * n_params * tokens_per_step)))


# endregion


def run_one(text: str, layers: int, width: int, budget: float, *, n_eval_batches: int = 32) -> dict:
    """Train one model until it has spent ``budget``, and measure its loss on held-out text."""
    seed_everything(SEED)
    tokenizer = CharTokenizer(text)
    train_data, val_data = split_data(tokenizer.encode(text))
    model = GPT(GPTConfig(vocab_size=tokenizer.vocab_size, n_layer=layers, d_model=width))
    n_params = model.n_params()
    steps = steps_for_budget(n_params, budget)
    config = TrainConfig(
        max_steps=steps,
        warmup_steps=max(1, min(100, steps // 10)),
        eval_every=steps + 1,  # measure once, at the end
        seed=SEED,
    )
    started = time.perf_counter()
    train(model, train_data, val_data, config)
    seconds = time.perf_counter() - started
    tokens = steps * BATCH * BLOCK
    return {
        "layers": layers,
        "width": width,
        "params": n_params,
        "budget": budget,
        "steps": steps,
        "tokens": tokens,
        "flops": training_flops(n_params, tokens),
        "tokens_per_param": tokens / n_params,
        "val_loss": estimate_loss(model, val_data, n_batches=n_eval_batches),
        "seconds": round(seconds, 1),
    }


# region: fit
def best_size(params: list[float], losses: list[float]) -> tuple[float, float]:
    """The size and loss at the bottom of one budget's curve.

    Along one budget the loss first falls (larger models learn more per token) and then rises
    (they read too few tokens). Take the best run and its two neighbors, fit a parabola to loss
    against log(size) through those three points, and return its lowest point.
    """
    i = int(np.clip(np.argmin(losses), 1, len(losses) - 2))
    x = np.log(np.asarray(params[i - 1 : i + 2], dtype=float))
    a, b, c = np.polyfit(x, np.asarray(losses[i - 1 : i + 2], dtype=float), 2)
    if a <= 0:  # no bottom: keep the best measured point
        j = int(np.argmin(losses))
        return float(params[j]), float(losses[j])
    x_min = float(np.clip(-b / (2 * a), x[0], x[-1]))
    return float(np.exp(x_min)), float(a * x_min**2 + b * x_min + c)


def power_law(budgets: list[float], values: list[float]) -> tuple[float, float]:
    """Fit ``value = k * budget ** exponent`` on a log-log scale. Returns (k, exponent)."""
    exponent, log_k = np.polyfit(np.log(budgets), np.log(values), 1)
    return float(np.exp(log_k)), float(exponent)


# endregion


def summarize(runs: list[dict], fit_budgets: tuple[float, ...] = FIT_BUDGETS) -> dict:
    """Best size and loss per budget, and two power laws fitted on ``fit_budgets`` only."""
    best = []
    for budget in sorted({run["budget"] for run in runs}):
        row = sorted((r for r in runs if r["budget"] == budget), key=lambda r: r["params"])
        size, loss = best_size([r["params"] for r in row], [r["val_loss"] for r in row])
        measured = min(row, key=lambda r: r["val_loss"])
        best.append(
            {
                "budget": budget,
                "best_params": size,
                "best_loss": loss,
                "best_tokens_per_param": budget / (6.0 * size * size),
                "measured_best_params": measured["params"],
                "measured_best_loss": measured["val_loss"],
            }
        )
    fit = [b for b in best if b["budget"] in fit_budgets]
    size_k, size_exp = power_law([b["budget"] for b in fit], [b["best_params"] for b in fit])
    loss_k, loss_exp = power_law([b["budget"] for b in fit], [b["best_loss"] for b in fit])
    return {
        "best": best,
        "fit_budgets": list(fit_budgets),
        "size_law": {"k": size_k, "exponent": size_exp},
        "loss_law": {"k": loss_k, "exponent": loss_exp},
    }


def run_all(text: str) -> dict:
    runs = []
    for budget in BUDGETS:
        for layers, width in SHAPES:
            n_params = GPT(GPTConfig(vocab_size=65, n_layer=layers, d_model=width)).n_params()
            if steps_for_budget(n_params, budget) > MAX_STEPS:
                continue
            result = run_one(text, layers, width, budget)
            runs.append(result)
            print(
                f"budget {budget:.0e}  {result['params']:>9,} params  {result['steps']:>6,} steps  "
                f"val {result['val_loss']:.3f}  {result['seconds']:.0f} s",
                flush=True,
            )
    return {"runs": runs, "summary": summarize(runs), "hardware": "4 CPU cores, no GPU"}


def load_or_run() -> dict:
    path = cache_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(run_all(tiny_shakespeare())), encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    path = cache_path()
    if path.exists():
        path.unlink()
    result = load_or_run()
    summary = result["summary"]
    for b in summary["best"]:
        print(
            f"budget {b['budget']:.0e}: best size {b['best_params']:,.0f} parameters, "
            f"{b['best_tokens_per_param']:.0f} tokens per parameter, loss {b['best_loss']:.3f}"
        )
    print("size law exponent", round(summary["size_law"]["exponent"], 2))
    print("loss law exponent", round(summary["loss_law"]["exponent"], 3))


if __name__ == "__main__":
    main()
