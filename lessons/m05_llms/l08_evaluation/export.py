"""Export the data that the "Evaluation" page shows.

    uv run python -m lessons.m05_llms.l08_evaluation.export

Writes to web/public/data/m05_llms/l08_evaluation/. Running it twice gives identical files.
Needs four small open models (about 2.7 GB, downloaded on the first run); takes about a
minute on 4 CPU cores.

* ``results.json``: the 200 questions, the probability every model gives to every option, and
  the statistics computed from them (accuracy, intervals, calibration, paired comparisons).
"""

from __future__ import annotations

from itertools import combinations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l08_evaluation.evaluation import (
    MODELS,
    Scorer,
    bootstrap_interval,
    correct_answers,
    evaluate,
    expected_calibration_error,
    make_scorer,
    paired_bootstrap,
    reliability_bins,
)
from lessons.m05_llms.l08_evaluation.tasks import TASKS, build_benchmark, chance_level

LESSON = "m05_llms/l08_evaluation"
SEED = 0


def summarize(correct: np.ndarray, rng: np.random.Generator) -> dict:
    low, high = bootstrap_interval(correct, rng)
    return {"accuracy": float(correct.mean()), "low": low, "high": high, "n": len(correct)}


def build(scorers: dict[str, Scorer], per_token: dict[str, Scorer] | None = None) -> dict:
    """Run every model on the benchmark and compute everything the page shows."""
    rng = seed_everything(SEED)
    questions = build_benchmark()
    task_of = np.array([q.task for q in questions])
    probs, correct, summary = {}, {}, {}
    for key, scorer in scorers.items():
        probs[key] = evaluate(scorer, questions)
        correct[key] = correct_answers(probs[key], questions)
        confidence = probs[key].max(axis=1)
        summary[key] = {
            **summarize(correct[key], rng),
            "ece": expected_calibration_error(confidence, correct[key]),
            "bins": reliability_bins(confidence, correct[key]),
            "tasks": {task: summarize(correct[key][task_of == task], rng) for task in TASKS},
        }
    comparisons = [
        {"a": a, "b": b, **paired_bootstrap(correct[a], correct[b], rng)}
        for b, a in combinations(scorers, 2)  # a is the later (larger) model
    ]
    return {
        "models": [
            {"key": key, "id": model_id, "label": label, "parameters_m": size}
            for key, model_id, label, size in MODELS
            if key in scorers
        ],
        "tasks": [
            {"key": task, "label": label, "chance": chance_level(task, questions)}
            for task, label in TASKS.items()
        ],
        "chance": chance_level(None, questions),
        "questions": [
            {"task": q.task, "prompt": q.prompt, "options": q.options, "answer": q.answer}
            for q in questions
        ],
        "probs": {key: np.round(p, 3) for key, p in probs.items()},
        "summary": summary,
        "comparisons": comparisons,
        # The same exam with another scoring rule: log-probability per token.
        "accuracy_per_token": {
            key: {
                "all": float(after.mean()),
                **{task: float(after[task_of == task].mean()) for task in TASKS},
            }
            for key, scorer in (per_token or {}).items()
            for after in [correct_answers(evaluate(scorer, questions), questions)]
        },
    }


def main() -> None:
    scorers = {key: make_scorer(model_id) for key, model_id, _, _ in MODELS}
    per_token = {key: make_scorer(model_id, per_token=True) for key, model_id, _, _ in MODELS}
    write_json(
        LESSON, "results", build(scorers, per_token), seed=SEED, digits=4, meta={"kind": "real"}
    )
    print(f"Exported data for {LESSON}")


if __name__ == "__main__":
    main()
