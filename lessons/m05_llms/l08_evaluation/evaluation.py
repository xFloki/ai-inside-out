"""Evaluation: a small eval harness, from scratch.

Three parts, as in every eval: a fixed set of questions (``tasks.py``), a way to
get an answer out of a model and score it, and statistics that say how much the
score can be trusted.

Run the demo from the repository root (it downloads four small open models the
first time, about 2.7 GB, and takes about 3 minutes on 4 CPU cores):

    uv run python -m lessons.m05_llms.l08_evaluation.evaluation
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.seeds import seed_everything
from lessons.m05_llms.l08_evaluation.tasks import TASKS, Question, build_benchmark, chance_level

MODELS = [
    ("gpt2", "openai-community/gpt2", "GPT-2 small", 124),
    ("smollm2-135m", "HuggingFaceTB/SmolLM2-135M-Instruct", "SmolLM2 135M", 135),
    ("smollm2-360m", "HuggingFaceTB/SmolLM2-360M-Instruct", "SmolLM2 360M", 362),
    ("qwen3-0.6b", "Qwen/Qwen3-0.6B", "Qwen3 0.6B", 596),
]

# A scorer takes a prompt and its options and returns one log-probability per option.
Scorer = Callable[[str, Sequence[str]], list[float]]


# region: score
@torch.no_grad()
def option_log_probs(
    model, tokenizer, prompt: str, options: Sequence[str], per_token: bool = False
) -> list[float]:
    """How likely is each option as the continuation of the prompt? One log-probability each.

    Long options add up more negative numbers. ``per_token`` divides each sum by its length.
    """
    n_prompt = len(tokenizer.encode(prompt, add_special_tokens=False))
    rows = [tokenizer.encode(prompt + option, add_special_tokens=False) for option in options]
    # One batch for all options. Shorter rows are padded on the right, which cannot
    # change anything before the padding in a model that only looks backwards.
    batch = torch.zeros((len(rows), max(map(len, rows))), dtype=torch.long)
    for row, ids in zip(batch, rows):
        row[: len(ids)] = torch.tensor(ids)
    logp = F.log_softmax(model(batch).logits.double(), dim=-1)  # (options, time, vocab)
    # Add up the log-probability of every token of the option, given what came before.
    sums = [
        float(sum(logp[k, t - 1, ids[t]] for t in range(n_prompt, len(ids))))
        for k, ids in enumerate(rows)
    ]
    if per_token:
        return [s / (len(ids) - n_prompt) for s, ids in zip(sums, rows)]
    return sums


def make_scorer(model_id: str, per_token: bool = False) -> Scorer:
    """Load a causal language model from Hugging Face and wrap it as a scorer."""
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(model_id).eval()
    return lambda prompt, options: option_log_probs(model, tokenizer, prompt, options, per_token)


def evaluate(scorer: Scorer, questions: list[Question]) -> np.ndarray:
    """Probability the model gives to every option of every question.

    The log-probabilities of a question's options are renormalized to sum to 1, so that
    the largest one can be read as the model's confidence in its answer. Rows of
    questions with fewer options are padded with zeros. ``(n_questions, max_options)``.
    """
    width = max(len(q.options) for q in questions)
    probs = np.zeros((len(questions), width))
    for row, question in zip(probs, questions):
        logp = np.array(scorer(question.prompt, question.options))
        row[: len(logp)] = np.exp(logp - logp.max()) / np.exp(logp - logp.max()).sum()
    return probs


def correct_answers(probs: np.ndarray, questions: list[Question]) -> np.ndarray:
    """1 where the option with the highest probability is the right one. ``(n_questions,)``."""
    return (probs.argmax(axis=1) == np.array([q.answer for q in questions])).astype(float)


# endregion


# region: statistics
def bootstrap_interval(
    correct: np.ndarray, rng: np.random.Generator, n_resamples: int = 2000, level: float = 0.95
) -> tuple[float, float]:
    """A confidence interval for accuracy: resample the questions, with replacement, many times.

    Each resample is a benchmark you could have written instead. The middle 95% of the
    accuracies you get is the range the "true" accuracy plausibly lies in.
    """
    n = len(correct)
    resampled = correct[rng.integers(0, n, size=(n_resamples, n))].mean(axis=1)
    tail = (1 - level) / 2
    return float(np.quantile(resampled, tail)), float(np.quantile(resampled, 1 - tail))


def paired_bootstrap(
    correct_a: np.ndarray, correct_b: np.ndarray, rng: np.random.Generator, n_resamples: int = 2000
) -> dict[str, float]:
    """Is model A better than model B, or did it get lucky with these questions?

    Both models answered the same questions, so resample questions and look at the
    difference on each resample. ``p_a_better`` is the share of resamples where A wins.
    """
    n = len(correct_a)
    picks = rng.integers(0, n, size=(n_resamples, n))
    differences = correct_a[picks].mean(axis=1) - correct_b[picks].mean(axis=1)
    return {
        "difference": float(correct_a.mean() - correct_b.mean()),
        "low": float(np.quantile(differences, 0.025)),
        "high": float(np.quantile(differences, 0.975)),
        "p_a_better": float((differences > 0).mean()),
    }


# endregion


# region: calibration
def reliability_bins(confidence: np.ndarray, correct: np.ndarray, n_bins: int = 5) -> list[dict]:
    """Group answers by how confident the model was and compare with how often it was right."""
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    index = np.clip(np.digitize(confidence, edges[1:-1]), 0, n_bins - 1)
    bins = []
    for b in range(n_bins):
        inside = index == b
        bins.append(
            {
                "low": float(edges[b]),
                "high": float(edges[b + 1]),
                "count": int(inside.sum()),
                "confidence": float(confidence[inside].mean()) if inside.any() else None,
                "accuracy": float(correct[inside].mean()) if inside.any() else None,
            }
        )
    return bins


def expected_calibration_error(
    confidence: np.ndarray, correct: np.ndarray, n_bins: int = 5
) -> float:
    """Average gap between confidence and accuracy, weighted by how many answers fall in each bin."""
    bins = reliability_bins(confidence, correct, n_bins)
    gaps = [b["count"] * abs(b["confidence"] - b["accuracy"]) for b in bins if b["count"]]
    return float(sum(gaps) / len(confidence))


# endregion


def main() -> None:
    rng = seed_everything(0)
    questions = build_benchmark()
    print(f"{len(questions)} questions, for example:")
    for q in questions[::40]:
        print(f"  [{q.task}] {q.prompt!r} -> {list(q.options)} (answer: {q.options[q.answer]!r})")
    print(f"\nblind guessing scores {chance_level(None, questions):.1%}\n")

    results = {}
    print(
        f"{'model':14s} {'accuracy':>8s}  {'95% interval':>14s}  {'ECE':>5s}   " + "  ".join(TASKS)
    )
    for key, model_id, label, _ in MODELS:
        probs = evaluate(make_scorer(model_id), questions)
        correct = correct_answers(probs, questions)
        results[key] = correct
        low, high = bootstrap_interval(correct, rng)
        ece = expected_calibration_error(probs.max(axis=1), correct)
        per_task = [correct[[q.task == t for q in questions]].mean() for t in TASKS]
        print(
            f"{label:14s} {correct.mean():8.1%}  {low:6.1%} - {high:6.1%}  {ece:5.3f}   "
            + "  ".join(f"{a:{len(t)}.0%}" for a, t in zip(per_task, TASKS))
        )

    print("\nIs each model better than the one above it? (paired bootstrap on the same questions)")
    keys = [m[0] for m in MODELS]
    for a, b in zip(keys[1:], keys):
        r = paired_bootstrap(results[a], results[b], rng)
        print(
            f"  {a} vs {b}: {r['difference']:+.1%} (95% interval {r['low']:+.1%} to "
            f"{r['high']:+.1%}), better in {r['p_a_better']:.0%} of resamples"
        )

    print("\nThe same exam, with each option's log-probability divided by its number of tokens:")
    for key, model_id, label, _ in MODELS:
        probs = evaluate(make_scorer(model_id, per_token=True), questions)
        after = correct_answers(probs, questions).mean()
        print(f"  {label:14s} {results[key].mean():5.1%} -> {after:5.1%}")

    question = next(q for q in questions if "Switzerland" in q.prompt)
    logp = np.array(make_scorer(MODELS[0][1])(question.prompt, question.options))
    print(f"\nGPT-2 on {question.prompt!r}: probability, and share among the options")
    for option, p in zip(question.options, np.exp(logp)):
        print(f"  {option:8s} {p:6.2%}  {p / np.exp(logp).sum():4.0%}")


if __name__ == "__main__":
    main()
