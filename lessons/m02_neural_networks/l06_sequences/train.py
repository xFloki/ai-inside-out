"""Train three character models on Tiny Shakespeare: a plain RNN, a GRU and an LSTM.

    uv run python -m lessons.m02_neural_networks.l06_sequences.train

Two to four minutes in total on 4 CPU cores, no GPU. Downloads Tiny Shakespeare
once (1.1 MB) into .cache/ and saves the three models to
.cache/m02_l06_sequences.pt. `export.py` turns that checkpoint into the files
the page loads.
"""

from __future__ import annotations

import time
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.data import cache_dir, tiny_shakespeare
from lessons.common.seeds import seed_everything

CELLS = ("rnn", "gru", "lstm")
SEED = 0
HIDDEN_SIZE = 64
SEQ_LEN = 64
BATCH_SIZE = 32
STEPS = 5000
LEARNING_RATE = 3e-3
CLIP_NORM = 1.0  # gradients longer than this are scaled down (they can explode as well as vanish)
VAL_FRACTION = 0.1
LOG_EVERY = 100


def checkpoint_path() -> Path:
    return cache_dir() / "m02_l06_sequences.pt"


# region: model
class CharModel(nn.Module):
    """Characters in, next-character logits out, with a recurrent layer in between."""

    def __init__(self, cell: str, vocab_size: int, hidden_size: int = HIDDEN_SIZE) -> None:
        super().__init__()
        layer = {"rnn": nn.RNN, "gru": nn.GRU, "lstm": nn.LSTM}[cell]
        self.vocab_size = vocab_size
        self.recurrent = layer(vocab_size, hidden_size, batch_first=True)
        self.head = nn.Linear(hidden_size, vocab_size)

    def forward(self, ids: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """ids: (batch, time). Returns logits (batch, time, vocab) and hidden states (batch, time, hidden)."""
        x = F.one_hot(ids, self.vocab_size).float()  # (batch, time, vocab)
        return self.forward_one_hot(x)

    def forward_one_hot(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        hidden, _ = self.recurrent(x)  # the hidden state after every character
        return self.head(hidden), hidden


# endregion


def load_text() -> tuple[list[str], torch.Tensor, torch.Tensor]:
    """Tiny Shakespeare as character ids, split into training and validation parts."""
    text = tiny_shakespeare()
    chars = sorted(set(text))
    index = {ch: i for i, ch in enumerate(chars)}
    ids = torch.tensor([index[ch] for ch in text])
    split = int(len(ids) * (1 - VAL_FRACTION))
    return chars, ids[:split], ids[split:]


def get_batch(ids: torch.Tensor, generator: torch.Generator) -> tuple[torch.Tensor, torch.Tensor]:
    starts = torch.randint(0, len(ids) - SEQ_LEN - 1, (BATCH_SIZE,), generator=generator)
    x = torch.stack([ids[s : s + SEQ_LEN] for s in starts])
    y = torch.stack([ids[s + 1 : s + SEQ_LEN + 1] for s in starts])  # the same text, one step ahead
    return x, y


@torch.no_grad()
def validation_loss(model: CharModel, val_ids: torch.Tensor, windows: int = 400) -> float:
    """Mean cross-entropy over evenly spaced validation windows (the same ones for every model)."""
    starts = torch.linspace(0, len(val_ids) - SEQ_LEN - 2, windows).long()
    x = torch.stack([val_ids[s : s + SEQ_LEN] for s in starts])
    y = torch.stack([val_ids[s + 1 : s + SEQ_LEN + 1] for s in starts])
    logits, _ = model(x)
    return F.cross_entropy(logits.flatten(0, 1), y.flatten()).item()


# region: train
def train(cell: str, chars: list[str], train_ids: torch.Tensor, val_ids: torch.Tensor) -> dict:
    seed_everything(SEED)
    generator = torch.Generator().manual_seed(SEED)
    model = CharModel(cell, len(chars))
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    log = {"step": [], "train_loss": [], "val_loss": []}
    for step in range(STEPS + 1):
        if step % LOG_EVERY == 0:
            log["step"].append(step)
            log["val_loss"].append(validation_loss(model, val_ids))
        if step == STEPS:
            break
        x, y = get_batch(train_ids, generator)
        logits, _ = model(x)
        loss = F.cross_entropy(logits.flatten(0, 1), y.flatten())
        optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), CLIP_NORM)
        optimizer.step()
        if step % LOG_EVERY == 0:
            log["train_loss"].append(loss.item())
    return {"state_dict": model.state_dict(), "log": log}


# endregion


def main() -> None:
    chars, train_ids, val_ids = load_text()
    print(f"{len(train_ids) + len(val_ids):,} characters, {len(chars)} distinct")
    models = {}
    for cell in CELLS:
        start = time.perf_counter()
        models[cell] = train(cell, chars, train_ids, val_ids)
        n_params = sum(v.numel() for v in models[cell]["state_dict"].values())
        print(
            f"  {cell:5s} {n_params:6,} parameters  "
            f"validation loss {models[cell]['log']['val_loss'][-1]:.3f}  "
            f"({time.perf_counter() - start:.0f} s)"
        )
    torch.save({"chars": chars, "models": models}, checkpoint_path())
    print(f"saved {checkpoint_path()}")


if __name__ == "__main__":
    main()
