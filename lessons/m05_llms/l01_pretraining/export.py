"""Export the data that the "Pretraining" page shows.

    uv run python -m lessons.m05_llms.l01_pretraining.export

Writes ``training.json`` to web/public/data/m05_llms/l01_pretraining/. It reads the run cached by
``train.py`` (and runs it first, about 2.5 minutes on 4 CPU cores, when the cache is empty), so
running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m05_llms.l01_pretraining.train import SEED, load_or_run

LESSON = "m05_llms/l01_pretraining"


def build(run: dict) -> dict:
    """Shape a training run for the page. Separate from writing, so tests can call it."""
    checkpoints = [
        {
            "step": c["step"],
            "train_loss": c["train_loss"],
            "val_loss": c["val_loss"],
            "word_rate": c["word_rate"],
            "sample": c["sample"],
            "known_spans": c["known_spans"],  # [start, end] of the words found in the corpus
            # p(true next character) at each position of the example window
            "window_probs": [round(p, 4) for p in c["window_probs"]],
            "probs": [round(p, 4) for p in c["probs"]],  # one per character of the vocabulary
        }
        for c in run["checkpoints"]
    ]
    return {
        "config": run["config"],
        "vocab": run["vocab"],
        "prompt": run["prompt"],
        "temperature": run["temperature"],
        "context": run["context"],
        "context_next": run["context_next"],
        "window": run["window"],
        "baselines": run["baselines"],
        "chance_word_rate": run["chance_word_rate"],  # real words from a table of character pairs
        # The loss of single training batches, every 10 steps: noisy, as training really looks.
        "steps": run["steps"],
        "train_loss": run["train_loss"],
        "lr": run["lr"],
        # The loss on fixed windows of the training and validation text, every 50 steps.
        "eval_steps": run["eval_steps"],
        "eval_train": run["eval_train"],
        "eval_val": run["eval_val"],
        "checkpoints": checkpoints,
    }


def main() -> None:
    path = write_json(LESSON, "training", build(load_or_run()), seed=SEED, digits=4)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
