"""Learning from another model: distillation and synthetic data, measured.

    uv run python -m lessons.m05_llms.l04_fine_tuning_lora.distill

About 7 minutes on 4 CPU cores. A teacher, the GPT that ``train.py`` pretrains before it is
fine-tuned, learns Tiny Shakespeare. Then a student about six times smaller is trained for the
same number of steps in three ways, and every model is scored on the same held-out Shakespeare:

1. on the real text, with the usual next-character targets (hard labels);
2. on the real text, copying the teacher's whole probability distribution (soft labels);
3. on text that the teacher wrote, with hard labels (synthetic data).

The first two are repeated on only 50,000 characters of real text, to see whether the teacher's
probabilities help more when real text is scarce.

A last experiment trains each generation of students only on text written by the one before,
and counts what disappears. Results are cached in
``.cache/m05_llms/l04_fine_tuning_lora/distill.json``; ``export.py`` copies them for the page.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import torch
import torch.nn.functional as F

from lessons.common.data import cache_dir, tiny_shakespeare
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l04_fine_tuning_lora.gpt import GPT, GPTConfig
from lessons.m05_llms.l04_fine_tuning_lora.train import (
    BLOCK_SIZE,
    N_HEAD,
    CharTokenizer,
    evaluate,
    fixed_batches,
    get_batch,
    make_tasks,
    pretrain,
)

SEED = 0
STUDENT_LAYERS, STUDENT_WIDTH = 1, 48
STUDENT_STEPS = 3000
GENERATED_ROWS, GENERATED_CHARS = 125, 8000  # one million characters of synthetic text
GENERATIONS = 3  # students trained only on the text of the one before
LITTLE_DATA = 50_000  # characters: 5% of the training text
LR = 3e-3


def cache_path() -> Path:
    return cache_dir() / "m05_llms" / "l04_fine_tuning_lora" / "distill.json"


# region: soft_loss
def soft_label_loss(student_logits: torch.Tensor, teacher_logits: torch.Tensor) -> torch.Tensor:
    """How far the student's distribution is from the teacher's, at every position.

    KL(teacher ‖ student): the teacher's probabilities weight the gap in log-probabilities.
    It is the cross-entropy against the teacher's distribution minus the teacher's own entropy,
    so it is zero exactly when the student copies the teacher. Unlike the usual target, one character
    with probability 1, the teacher's distribution also says which wrong answers were close:
    after "I pray yo", "u" is almost certain, while after "I " dozens of words are plausible.
    """
    vocab = student_logits.size(-1)
    return F.kl_div(
        F.log_softmax(student_logits.reshape(-1, vocab), dim=-1),
        F.log_softmax(teacher_logits.reshape(-1, vocab), dim=-1),
        log_target=True,
        reduction="batchmean",
    )


# endregion


def train_student(
    data: torch.Tensor,
    vocab_size: int,
    loss_of: Callable[[GPT, torch.Tensor, torch.Tensor], torch.Tensor],
    *,
    steps: int = STUDENT_STEPS,
) -> GPT:
    """Train a fresh student on ``data`` with ``loss_of(student, x, y)``."""
    seed_everything(SEED)
    student = GPT(GPTConfig(vocab_size, BLOCK_SIZE, STUDENT_LAYERS, N_HEAD, STUDENT_WIDTH))
    optimizer = torch.optim.AdamW(student.parameters(), lr=LR, weight_decay=0.1)
    generator = torch.Generator().manual_seed(SEED)
    for step in range(steps):
        for group in optimizer.param_groups:
            group["lr"] = LR * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * step / steps)))
        x, y = get_batch(data, generator)
        loss = loss_of(student, x, y)
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(student.parameters(), 1.0)
        optimizer.step()
    return student


@torch.no_grad()
def write_text(model: GPT, tokenizer: CharTokenizer, rows: int, chars: int, seed: int) -> str:
    """Let ``model`` write ``rows`` texts of ``chars`` characters, at temperature 1."""
    generator = torch.Generator().manual_seed(seed)
    model.eval()
    start = torch.full((rows, 1), tokenizer.stoi["\n"], dtype=torch.long)
    out = model.generate(start, chars, temperature=1.0, generator=generator)
    model.train()
    return "\n".join(tokenizer.decode(row[1:]) for row in out.tolist())


def describe_text(text: str, reference_words: set[str], rare_words: set[str]) -> dict:
    """What a corpus still contains: distinct words, real words, rare words of the plays."""
    words = re.findall(r"[a-z]+", text.lower())
    distinct = set(words)
    return {
        "chars": len(text),
        "distinct_words": len(distinct),
        "real_word_share": sum(w in reference_words for w in words) / max(1, len(words)),
        "rare_words_kept": len(distinct & rare_words) / len(rare_words),
    }


def run() -> dict:
    seed_everything(SEED)
    text = tiny_shakespeare()
    tokenizer, tasks = make_tasks(text)
    vocab = len(tokenizer.chars)
    train_data = tasks["old_train"]
    val_batches = fixed_batches(tasks["old_val"], SEED + 1)
    train_text = tokenizer.decode(train_data)

    counts = Counter(re.findall(r"[a-z]+", train_text.lower()))
    reference_words = {w for w in counts if len(w) > 1 or w in {"a", "i", "o"}}
    rare_words = {w for w, n in counts.items() if n == 2}  # words the plays use exactly twice

    teacher, _ = pretrain(tokenizer, tasks)
    teacher.eval()
    for p in teacher.parameters():
        p.requires_grad_(False)

    def hard(student: GPT, x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        return F.cross_entropy(student(x).flatten(0, 1), y.flatten())

    def soft(student: GPT, x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        with torch.no_grad():
            teacher_logits = teacher(x)
        return soft_label_loss(student(x), teacher_logits)

    synthetic = write_text(teacher, tokenizer, GENERATED_ROWS, GENERATED_CHARS, SEED)
    synthetic_data = tokenizer.encode(synthetic)

    little = train_data[:LITTLE_DATA]  # the same comparison when real text is scarce
    students = {
        "hard": train_student(train_data, vocab, hard),
        "soft": train_student(train_data, vocab, soft),
        "synthetic": train_student(synthetic_data, vocab, hard),
        "hard, little text": train_student(little, vocab, hard),
        "soft, little text": train_student(little, vocab, soft),
    }
    n_student = sum(p.numel() for p in students["hard"].parameters())
    results = {
        "teacher": {
            "params": sum(p.numel() for p in teacher.parameters()),
            "val_loss": evaluate(teacher, val_batches),
        },
        "students": {
            name: {"params": n_student, "val_loss": evaluate(model, val_batches)}
            for name, model in students.items()
        },
    }

    # Generations: each student reads only what the previous model wrote.
    chain = [
        {
            "name": "the plays",
            "val_loss": None,
            **describe_text(train_text, reference_words, rare_words),
        }
    ]
    data, writer = train_data, None
    for generation in range(GENERATIONS + 1):
        if writer is not None:
            written = write_text(writer, tokenizer, GENERATED_ROWS, GENERATED_CHARS, generation)
            data = tokenizer.encode(written)
            chain.append(
                {
                    "name": f"written by generation {generation - 1}",
                    "val_loss": evaluate(writer, val_batches),
                    **describe_text(written, reference_words, rare_words),
                }
            )
        if generation == GENERATIONS:
            break
        writer = students["hard"] if generation == 0 else train_student(data, vocab, hard)
    results["generations"] = chain
    results["student_steps"] = STUDENT_STEPS
    results["little_data"] = LITTLE_DATA
    results["rare_words"] = len(rare_words)
    return results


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
    result = load_or_run()
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
