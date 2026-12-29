"""The full pretraining run behind the page: 3,000 steps on Tiny Shakespeare.

    uv run python -m lessons.m05_llms.l01_pretraining.train

About 2.5 minutes on 4 CPU cores, no GPU. At 16 checkpoints the run stops to look at the model:
its loss on fixed windows, the text it writes from the same prompt with the same dice rolls, the
share of real words over 40 such texts, and the probabilities it gives to the next character of
one fixed context. The result is cached in ``.cache/m05_llms/l01_pretraining/run.json``;
``export.py`` turns it into the page's data.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.data import cache_dir, tiny_shakespeare
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l01_pretraining.gpt import GPT, GPTConfig
from lessons.m05_llms.l01_pretraining.pretraining import (
    CharTokenizer,
    TrainConfig,
    bigram_loss,
    sample_text,
    split_data,
    train,
    uniform_loss,
    unigram_loss,
)

SEED = 0
CHECKPOINTS = (0, 10, 25, 50, 100, 150, 200, 300, 400, 500, 750, 1000, 1500, 2000, 2500, 3000)
PROMPT = "ROMEO:"
SAMPLE_CHARS = 240
WORD_RATE_SAMPLES = 40  # one sample holds about 50 words, too few to measure a share with
TEMPERATURE = 0.8
# A context whose next character a reader can guess. "I pray yo" occurs 9 times in the
# validation text, which the model never trains on, and "u" follows every time.
CONTEXT = "I pray yo"
CONTEXT_NEXT = "u"
WINDOW = CONTEXT + CONTEXT_NEXT  # one training window: 10 characters, 9 questions
HARDWARE = "4 CPU cores, no GPU"


def run_path() -> Path:
    return cache_dir() / "m05_llms" / "l01_pretraining" / "run.json"


def words_of(text: str) -> set[str]:
    """Every distinct word of the corpus. One letter is a word only if it is a, I or O.

    The corpus is full of lone letters that are not words, like the "s" of "that's". Counting
    them would call half of an untrained model's noise real words.
    """
    found = set(re.findall(r"[a-z]+", text.lower()))
    return {word for word in found if len(word) > 1 or word in {"a", "i", "o"}}


def word_rate(sample: str, known_words: set[str]) -> float:
    """Share of the words in ``sample`` that occur somewhere in the corpus."""
    words = re.findall(r"[a-z]+", sample.lower())
    if not words:
        return 0.0
    return sum(word in known_words for word in words) / len(words)


@torch.no_grad()
def pooled_word_rate(
    model: GPT,
    tokenizer: CharTokenizer,
    prompt: str,
    n_chars: int,
    known_words: set[str],
    seed: int,
) -> float:
    """Share of real words over ``WORD_RATE_SAMPLES`` samples, written side by side in one batch."""
    generator = torch.Generator().manual_seed(seed)
    model.eval()
    idx = torch.tensor([tokenizer.encode(prompt)] * WORD_RATE_SAMPLES, dtype=torch.long)
    out = model.generate(idx, n_chars, temperature=TEMPERATURE, generator=generator)
    model.train()
    texts = [tokenizer.decode(row[len(prompt) :]) for row in out.tolist()]
    return word_rate("\n".join(texts), known_words)


def chance_word_rate(text: str, *, n_chars: int = 60_000, seed: int = 0) -> float:
    """Share of real words in text written by a table of character pairs.

    The yardstick for ``word_rate``: this table knows nothing beyond the previous character, so
    the short words it hits are hits by chance. Same sampling temperature as the samples.
    """
    tokenizer = CharTokenizer(text)
    ids = np.asarray(tokenizer.encode(text))
    ids = ids[: int(0.9 * len(ids))]
    counts = np.ones((tokenizer.vocab_size, tokenizer.vocab_size))
    np.add.at(counts, (ids[:-1], ids[1:]), 1.0)
    weights = counts ** (1 / TEMPERATURE)
    cumulative = np.cumsum(weights / weights.sum(axis=1, keepdims=True), axis=1)
    out = [int(ids[0])]
    for u in np.random.default_rng(seed).random(n_chars):
        out.append(min(int(np.searchsorted(cumulative[out[-1]], u)), tokenizer.vocab_size - 1))
    return word_rate(tokenizer.decode(out), words_of(text))


@torch.no_grad()
def next_token_probs(model: GPT, tokenizer: CharTokenizer, context: str) -> list[float]:
    """The model's distribution over the token that follows ``context``."""
    model.eval()
    idx = torch.tensor([tokenizer.encode(context)], dtype=torch.long)
    probs = F.softmax(model(idx)[0, -1], dim=-1)  # (vocab_size,)
    model.train()
    return probs.tolist()


def known_spans(sample: str, known_words: set[str]) -> list[list[int]]:
    """``[start, end]`` of every word of ``sample`` that occurs in the corpus."""
    return [
        [match.start(), match.end()]
        for match in re.finditer(r"[A-Za-z]+", sample)
        if match.group().lower() in known_words
    ]


@torch.no_grad()
def window_probs(model: GPT, tokenizer: CharTokenizer, window: str) -> list[float]:
    """For each position of ``window``, the probability the model gives to the true next token."""
    model.eval()
    ids = torch.tensor([tokenizer.encode(window)], dtype=torch.long)
    probs = F.softmax(model(ids[:, :-1])[0], dim=-1)  # (time, vocab_size)
    model.train()
    return probs.gather(1, ids[0, 1:, None])[:, 0].tolist()  # (time,)


def run(
    text: str,
    gpt: dict | None = None,
    config: TrainConfig | None = None,
    *,
    checkpoints: tuple[int, ...] = CHECKPOINTS,
    context: str = CONTEXT,
    context_next: str = CONTEXT_NEXT,
    window: str = WINDOW,
    prompt: str = PROMPT,
    sample_chars: int = SAMPLE_CHARS,
) -> dict:
    """Pretrain a GPT on ``text`` and return everything the page shows, as plain Python values."""
    config = config or TrainConfig()
    seed_everything(config.seed)
    tokenizer = CharTokenizer(text)
    ids = tokenizer.encode(text)
    train_data, val_data = split_data(ids)
    n_train = len(train_data)
    model = GPT(GPTConfig(vocab_size=tokenizer.vocab_size, **(gpt or {})))
    known_words = words_of(text)

    snapshots: list[dict] = []

    measuring = 0.0  # seconds spent counting words, which is not training

    def look(step: int, model: GPT) -> None:
        nonlocal measuring
        sample = sample_text(
            model, tokenizer, prompt, sample_chars, temperature=TEMPERATURE, seed=config.seed
        )
        began = time.perf_counter()
        rate = pooled_word_rate(model, tokenizer, prompt, sample_chars, known_words, config.seed)
        measuring += time.perf_counter() - began
        snapshots.append(
            {
                "step": step,
                "sample": sample,
                "word_rate": rate,
                "known_spans": known_spans(sample, known_words),
                "window_probs": window_probs(model, tokenizer, window),
                "probs": next_token_probs(model, tokenizer, context),
            }
        )

    started = time.perf_counter()
    history = train(
        model, train_data, val_data, config, checkpoints=checkpoints, on_checkpoint=look
    )
    seconds = time.perf_counter() - started - measuring

    for snapshot in snapshots:
        at = history["eval_steps"].index(snapshot["step"])
        snapshot["train_loss"] = history["eval_train"][at]
        snapshot["val_loss"] = history["eval_val"][at]

    return {
        "config": {
            "n_params": model.n_params(),
            "n_layer": model.config.n_layer,
            "n_head": model.config.n_head,
            "d_model": model.config.d_model,
            "block_size": model.config.block_size,
            "batch_size": config.batch_size,
            "max_steps": config.max_steps,
            "max_lr": config.max_lr,
            "warmup_steps": config.warmup_steps,
            "vocab_size": tokenizer.vocab_size,
            "corpus_chars": len(text),
            "train_chars": n_train,
            "val_chars": len(ids) - n_train,
            "tokens_per_step": config.batch_size * model.config.block_size,
            "seconds": round(seconds),
            "hardware": HARDWARE,
        },
        "vocab": tokenizer.chars,
        "prompt": prompt,
        "temperature": TEMPERATURE,
        "context": context,
        "context_next": context_next,
        "window": window,
        "baselines": {
            "uniform": uniform_loss(tokenizer.vocab_size),
            "unigram": unigram_loss(ids[:n_train], ids[n_train:], tokenizer.vocab_size),
            "bigram": bigram_loss(ids[:n_train], ids[n_train:], tokenizer.vocab_size),
        },
        "chance_word_rate": chance_word_rate(text),
        "steps": history["steps"],
        "train_loss": history["train_loss"],
        "lr": history["lr"],
        "eval_steps": history["eval_steps"],
        "eval_train": history["eval_train"],
        "eval_val": history["eval_val"],
        "checkpoints": snapshots,
    }


def load_or_run() -> dict:
    """The cached run, or a fresh one (about 2.5 minutes) when the cache is empty."""
    path = run_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        result = run(tiny_shakespeare())
        path.write_text(json.dumps(result), encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    path = run_path()
    if path.exists():
        path.unlink()
    result = load_or_run()
    config = result["config"]
    print(f"{config['n_params']:,} parameters, {config['max_steps']} steps, {config['seconds']} s")
    for snapshot in result["checkpoints"]:
        print(
            f"step {snapshot['step']:5d}  train {snapshot['train_loss']:.3f}  "
            f"val {snapshot['val_loss']:.3f}  real words {snapshot['word_rate']:.0%}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
