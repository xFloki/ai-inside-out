"""The experiment behind the lesson: full fine-tuning against LoRA at five ranks.

    uv run python -m lessons.m05_llms.l04_fine_tuning_lora.train

1. Pretrain a small character-level GPT on Tiny Shakespeare.
2. Fine-tune it on a new task, the same plays written in capital letters: not at all, with full
   fine-tuning, and with LoRA at ranks 1, 2, 4, 8 and 16 on two choices of matrices (the query
   and value projections only, as in the LoRA paper, and every linear layer of every block).
   Same data, same number of steps.
3. Measure each result on the new task and on the old one, and keep the matrices of one layer.

Takes about 12 minutes on 4 CPU cores, no GPU. Results are cached under
``.cache/m05_llms/l04_fine_tuning_lora/``; ``export.py`` turns them into the page's data.
"""

from __future__ import annotations

import copy
import math
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.data import cache_dir, tiny_shakespeare
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l04_fine_tuning_lora.fine_tuning_lora import (
    add_lora,
    count_trainable,
    lora_layers,
    remove_lora,
)
from lessons.m05_llms.l04_fine_tuning_lora.gpt import GPT, GPTConfig

LESSON = "m05_llms/l04_fine_tuning_lora"
SEED = 0

BLOCK_SIZE, N_LAYER, N_HEAD, D_MODEL = 64, 4, 4, 64
BATCH_SIZE = 32
PRETRAIN_STEPS, PRETRAIN_LR = 3000, 1e-3
FINETUNE_STEPS = 1000
LORA_LR, FULL_LR = 3e-3, 1e-3
RANKS = (1, 2, 4, 8, 16)
ALPHA = 8.0
# Which linear layers of each block get an adapter. "attention" is the choice of the LoRA paper.
TARGET_SETS = {
    "attention": ("query", "value"),
    "all": ("query", "key", "value", "proj", "fc", "out"),
}
SHOWN_LAYER = "blocks.0.attn.value"  # the matrix whose update the page draws
EVAL_BATCHES = 20  # 20 × 32 windows of 64 characters, the same ones at every evaluation
EVAL_POINTS = 20
PROMPT = "ROMEO:\n"
SAMPLE_CHARS = 200
SAMPLE_TEMPERATURE = 0.8


# ------------------------------------------------------------------------------- data


class CharTokenizer:
    """One token per distinct character of the corpus."""

    def __init__(self, text: str) -> None:
        self.chars = sorted(set(text))
        self.stoi = {ch: i for i, ch in enumerate(self.chars)}

    def encode(self, text: str) -> torch.Tensor:
        return torch.tensor([self.stoi[ch] for ch in text], dtype=torch.long)

    def decode(self, ids) -> str:
        return "".join(self.chars[int(i)] for i in ids)


def make_tasks(text: str) -> tuple[CharTokenizer, dict[str, torch.Tensor]]:
    """The old task is the text as written. The new task is the same text in capitals."""
    tokenizer = CharTokenizer(text)
    split = int(0.9 * len(text))
    data = {
        "old_train": tokenizer.encode(text[:split]),
        "old_val": tokenizer.encode(text[split:]),
        "new_train": tokenizer.encode(text[:split].upper()),
        "new_val": tokenizer.encode(text[split:].upper()),
    }
    return tokenizer, data


def get_batch(
    data: torch.Tensor, generator: torch.Generator, block_size: int = BLOCK_SIZE
) -> tuple[torch.Tensor, torch.Tensor]:
    """Random windows of text, and the same windows shifted by one character as targets."""
    starts = torch.randint(len(data) - block_size - 1, (BATCH_SIZE,), generator=generator)
    x = torch.stack([data[s : s + block_size] for s in starts])  # (batch, time)
    y = torch.stack([data[s + 1 : s + block_size + 1] for s in starts])
    return x, y


def fixed_batches(data: torch.Tensor, seed: int, block_size: int = BLOCK_SIZE) -> list:
    generator = torch.Generator().manual_seed(seed)
    return [get_batch(data, generator, block_size) for _ in range(EVAL_BATCHES)]


@torch.no_grad()
def evaluate(model: nn.Module, batches: list) -> float:
    """Mean next-character loss over a fixed set of batches."""
    model.eval()
    losses = [F.cross_entropy(model(x).flatten(0, 1), y.flatten()).item() for x, y in batches]
    model.train()
    return sum(losses) / len(losses)


# --------------------------------------------------------------------------- training


def train(
    model: nn.Module,
    data: torch.Tensor,
    *,
    steps: int,
    lr: float,
    seed: int,
    eval_batches: list | None = None,
    eval_points: int = EVAL_POINTS,
    block_size: int = BLOCK_SIZE,
) -> dict[str, list]:
    """AdamW on whatever parameters of ``model`` still require gradients."""
    generator = torch.Generator().manual_seed(seed)
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=lr, weight_decay=0.0)
    curve: dict[str, list] = {"steps": [], "loss": []}
    every = max(1, steps // eval_points)
    for step in range(steps + 1):
        if eval_batches is not None and step % every == 0:
            curve["steps"].append(step)
            curve["loss"].append(evaluate(model, eval_batches))
        if step == steps:
            break
        for group in optimizer.param_groups:  # cosine decay to a tenth of the learning rate
            group["lr"] = lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * step / steps)))
        x, y = get_batch(data, generator, block_size)
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return curve


def sample(model: GPT, tokenizer: CharTokenizer, seed: int = SEED) -> str:
    """Text the model writes after the prompt. Same prompt and seed for every model."""
    generator = torch.Generator().manual_seed(seed)
    model.eval()
    idx = tokenizer.encode(PROMPT)[None, :]
    out = model.generate(idx, SAMPLE_CHARS, temperature=SAMPLE_TEMPERATURE, generator=generator)
    model.train()
    return tokenizer.decode(out[0, len(PROMPT) :])


def upper_rate(text: str) -> float:
    """Share of the letters in ``text`` that are capitals."""
    letters = [ch for ch in text if ch.isalpha()]
    return sum(ch.isupper() for ch in letters) / max(1, len(letters))


def get_module(model: nn.Module, name: str) -> nn.Module:
    return dict(model.named_modules())[name]


# ------------------------------------------------------------------------- experiment


def pretrain(tokenizer: CharTokenizer, data: dict[str, torch.Tensor]) -> tuple[GPT, dict]:
    torch.manual_seed(SEED)
    config = GPTConfig(len(tokenizer.chars), BLOCK_SIZE, N_LAYER, N_HEAD, D_MODEL)
    model = GPT(config)
    curve = train(
        model,
        data["old_train"],
        steps=PRETRAIN_STEPS,
        lr=PRETRAIN_LR,
        seed=SEED,
        eval_batches=fixed_batches(data["old_val"], SEED + 1),
    )
    return model, curve


def fine_tune_one(
    pretrained: GPT,
    rank: int | None,
    tokenizer: CharTokenizer,
    data: dict,
    batches: dict,
    targets: tuple[str, ...] = TARGET_SETS["attention"],
) -> dict:
    """One row of the comparison. ``rank`` 0 is no fine-tuning, ``None`` is full fine-tuning."""
    torch.manual_seed(SEED + 100)  # the same starting A for a given rank on every run
    model = copy.deepcopy(pretrained)
    total = sum(p.numel() for p in model.parameters())
    if rank is None:
        lr = FULL_LR
    elif rank > 0:
        add_lora(model, rank, ALPHA, targets)
        lr = LORA_LR
    else:
        for p in model.parameters():
            p.requires_grad = False
        lr = 0.0

    trainable = count_trainable(model)
    if trainable:
        curve = train(
            model,
            data["new_train"],
            steps=FINETUNE_STEPS,
            lr=lr,
            seed=SEED + 2,
            eval_batches=batches["new"],
        )
    else:
        curve = {"steps": [0], "loss": [evaluate(model, batches["new"])]}

    text = sample(model, tokenizer)
    result = {
        "rank": rank,
        "trainable_params": trainable,
        "trainable_percent": 100 * trainable / total,
        "loss_curve": curve,
        "final_loss_new": evaluate(model, batches["new"]),
        "final_loss_old": evaluate(model, batches["old"]),
        "upper_rate": upper_rate(text),
        "sample": text,
    }

    shown = get_module(model, SHOWN_LAYER)
    w0 = get_module(pretrained, SHOWN_LAYER).weight.detach()
    if rank is None:
        result["delta"] = (shown.weight.detach() - w0).clone()
    elif rank > 0:
        result["A"] = shown.A.detach().clone()
        result["B"] = shown.B.detach().clone()
        result["delta"] = shown.delta().detach().clone()
        # Every adapted matrix, to see where the change went.
        result["delta_norms"] = {
            name: layer.delta().norm().item() for name, layer in lora_layers(model).items()
        }
        # Switch the adapter off: the pretrained model must come back exactly.
        remove_lora(model)
        result["loss_old_without_adapter"] = evaluate(model, batches["old"])
    if "delta" in result:
        result["singular_values"] = torch.linalg.svdvals(result["delta"])
    return result


def run_experiment(verbose: bool = True) -> dict:
    seed_everything(SEED)
    tokenizer, data = make_tasks(tiny_shakespeare())
    batches = {
        "old": fixed_batches(data["old_val"], SEED + 1),
        "new": fixed_batches(data["new_val"], SEED + 1),
    }

    pretrained, pretrain_curve = pretrain(tokenizer, data)
    if verbose:
        print(f"pretrained: validation loss {pretrain_curve['loss'][-1]:.3f}")

    settings = [("base", 0, ()), ("full", None, ())]
    for name, targets in TARGET_SETS.items():
        settings += [(f"{name}_r{r}", r, targets) for r in RANKS]
    runs = {}
    for key, rank, targets in settings:
        runs[key] = fine_tune_one(pretrained, rank, tokenizer, data, batches, targets)
        runs[key]["targets"] = list(targets)
        if verbose:
            r = runs[key]
            print(
                f"{key:>13}: trainable {r['trainable_params']:>7,} ({r['trainable_percent']:6.2f}%)"
                f"  new task {r['final_loss_new']:.3f}  old task {r['final_loss_old']:.3f}"
                f"  capitals {100 * r['upper_rate']:.0f}%"
            )

    return {
        "chars": tokenizer.chars,
        "n_params": sum(p.numel() for p in pretrained.parameters()),
        "pretrain_curve": pretrain_curve,
        "W0": get_module(pretrained, SHOWN_LAYER).weight.detach().clone(),
        "runs": runs,
    }


def results_path() -> Path:
    path = cache_dir() / LESSON / "results.pt"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def load_results() -> dict:
    """The cached results of the experiment. Runs it first if they are not there."""
    path = results_path()
    if not path.exists():
        torch.save(run_experiment(), path)
    return torch.load(path, weights_only=True)


def main() -> None:
    path = results_path()
    torch.save(run_experiment(), path)
    print(f"saved {path}")


if __name__ == "__main__":
    main()
