"""When the exam leaks into the training data: a contamination experiment, measured.

    uv run python -m lessons.m05_llms.l09_scaling.contamination

About 7 minutes on 4 CPU cores. The exam: 200 passages of 64 characters from text the model
never trains on (the last 10% of Tiny Shakespeare). The score: how often the model's top guess
for the next character is right, over every position of every passage. The model is the small
GPT of this lesson, trained four times for 3,000 steps:

* clean: on the training text only;
* leaked once / leaked four times: the first 100 passages of the exam are pasted into the
  training text once, or four times;
* leaked, lowercased: the same 100 passages four times, but in lowercase. This looks like a way
  to hide them from a check for copied text, yet the check still finds 82 of the 100.

The score is reported separately for the leaked half and the other half. Results are cached in
``.cache/m05_llms/l09_scaling/contamination.json``; ``export.py`` copies them for the page.
"""

from __future__ import annotations

import json
from pathlib import Path

import torch

from lessons.common.data import cache_dir, tiny_shakespeare
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l09_scaling.gpt import GPT, GPTConfig
from lessons.m05_llms.l09_scaling.training import (
    CharTokenizer,
    TrainConfig,
    split_data,
    train,
)

SEED = 0
N_PASSAGES, PASSAGE_CHARS = 200, 64
N_LEAKED = 100
NGRAM = 25  # characters; about five words


def exam_passages(held_out: str, n: int = N_PASSAGES, chars: int = PASSAGE_CHARS) -> list[str]:
    """``n`` passages spread evenly over the held-out text, none overlapping."""
    stride = len(held_out) // n
    return [held_out[i * stride : i * stride + chars] for i in range(n)]


# region: detect
def ngrams(text: str, n: int = NGRAM) -> set[str]:
    return {text[i : i + n] for i in range(len(text) - n + 1)}


def flag_contaminated(passages: list[str], training_text: str, n: int = NGRAM) -> list[bool]:
    """A passage is flagged when any run of ``n`` characters of it occurs in the training text.

    This is the usual check, done with words instead of characters on real corpora (GPT-3 used
    runs of 13 words). It finds copies. It cannot find a passage that was reworded.
    """
    seen = ngrams(training_text, n)
    return [any(gram in seen for gram in ngrams(p, n)) for p in passages]


# endregion


@torch.no_grad()
def next_char_accuracy(model: GPT, tokenizer: CharTokenizer, passages: list[str]) -> list[float]:
    """For each passage, the share of positions where the top guess is the true next character."""
    model.eval()
    ids = torch.tensor([tokenizer.encode(p) for p in passages], dtype=torch.long)
    guesses = model(ids[:, :-1]).argmax(dim=-1)  # (passages, positions)
    return (guesses == ids[:, 1:]).float().mean(dim=1).tolist()


def run() -> dict:
    text = tiny_shakespeare()
    tokenizer = CharTokenizer(text)
    train_data, val_data = split_data(tokenizer.encode(text))
    train_text = tokenizer.decode(train_data.tolist())
    passages = exam_passages(tokenizer.decode(val_data.tolist()))
    leaked = passages[:N_LEAKED]

    variants = {
        "clean": "",
        "leaked once": "\n".join(leaked),
        "leaked four times": "\n".join(leaked * 4),
        "leaked four times, lowercased": "\n".join(p.lower() for p in leaked * 4),
    }
    results = []
    for name, extra in variants.items():
        seed_everything(SEED)
        corpus = train_text + "\n" + extra if extra else train_text
        data = torch.tensor(tokenizer.encode(corpus), dtype=torch.long)
        model = GPT(GPTConfig(vocab_size=tokenizer.vocab_size))
        train(model, data, val_data, TrainConfig(eval_every=10_000, seed=SEED))
        scores = next_char_accuracy(model, tokenizer, passages)
        flags = flag_contaminated(passages, corpus)
        results.append(
            {
                "name": name,
                "leaked_score": sum(scores[:N_LEAKED]) / N_LEAKED,
                "other_score": sum(scores[N_LEAKED:]) / (N_PASSAGES - N_LEAKED),
                "score": sum(scores) / N_PASSAGES,
                "flagged": sum(flags),
                "flagged_leaked": sum(flags[:N_LEAKED]),
            }
        )
        print(results[-1], flush=True)
    return {
        "passages": N_PASSAGES,
        "leaked": N_LEAKED,
        "passage_chars": PASSAGE_CHARS,
        "ngram": NGRAM,
        "example": leaked[0],
        "runs": results,
    }


def cache_path() -> Path:
    return cache_dir() / "m05_llms" / "l09_scaling" / "contamination.json"


def load_or_run() -> dict:
    path = cache_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(run()), encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    path = cache_path()
    if path.exists():
        path.unlink()
    for run in load_or_run()["runs"]:
        print(run)


if __name__ == "__main__":
    main()
