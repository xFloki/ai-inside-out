"""Export the data that the "Sequences" page shows.

    uv run python -m lessons.m02_neural_networks.l06_sequences.export

Reads the checkpoint written by `train.py` (and trains first if there is none,
two to four minutes). Writes to web/public/data/m02_neural_networks/l06_sequences/:

* ``models.json``: the three trained models (size, validation loss, a text sample)
  and, for four lines of Shakespeare none of them saw in training, what each
  model predicts after every character;
* ``hidden.bin`` + ``hidden.tensors.json``: the hidden state after every character
  of those lines, computed with the from-scratch NumPy steps of `rnn.py` and `gates.py`;
* ``influence.bin`` + ``influence.tensors.json``: for every pair of positions, how
  strongly the prediction at the later one depends on the character at the earlier one;
* ``fading.json``: that dependence against distance, averaged over 200 passages.

Running it twice gives identical files.
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l06_sequences import train as training
from lessons.m02_neural_networks.l06_sequences.gates import gru_step, lstm_step
from lessons.m02_neural_networks.l06_sequences.rnn import one_hot, rnn_step

LESSON = "m02_neural_networks/l06_sequences"
SEED = 0
PRESETS = [
    "I have a daughter, sir, called Katharina.",
    "A man well known throughout all Italy.",
    "We will go walk a little in the orchard,",
    "And every day I cannot come to woo.",
]
TOP_K = 3
SAMPLE_LENGTH = 200
FADING_WINDOWS = 200
FADING_LENGTH = 64
SPACE_UNIT_CHARS = 5000
CELL_NAMES = {"rnn": "RNN", "gru": "GRU", "lstm": "LSTM"}


def load_checkpoint() -> dict:
    path = training.checkpoint_path()
    if not path.exists():
        training.main()
    return torch.load(path)


def load_models(checkpoint: dict) -> dict[str, training.CharModel]:
    models = {}
    for cell in training.CELLS:
        model = training.CharModel(cell, len(checkpoint["chars"]))
        model.load_state_dict(checkpoint["models"][cell]["state_dict"])
        models[cell] = model.eval()
    return models


def numpy_states(cell: str, model: training.CharModel, ids: list[int]) -> np.ndarray:
    """Hidden state after every character, (T, hidden), from the from-scratch NumPy steps."""
    w = {
        name: value.detach().numpy().astype(np.float64)
        for name, value in model.recurrent.named_parameters()
    }
    hidden_size = w["weight_hh_l0"].shape[1]
    gates = {
        "weight_ih": w["weight_ih_l0"],
        "weight_hh": w["weight_hh_l0"],
        "bias_ih": w["bias_ih_l0"],
        "bias_hh": w["bias_hh_l0"],
    }
    plain = {
        "W_xh": w["weight_ih_l0"],
        "W_hh": w["weight_hh_l0"],
        "b_h": w["bias_ih_l0"] + w["bias_hh_l0"],
    }
    h, c = np.zeros(hidden_size), np.zeros(hidden_size)
    states = []
    for index in ids:
        x = one_hot(index, model.vocab_size)
        if cell == "rnn":
            h = rnn_step(plain, x, h)
        elif cell == "gru":
            h = gru_step(gates, x, h)
        else:
            h, c = lstm_step(gates, x, h, c)
        states.append(h)
    return np.array(states)


def influence(model: training.CharModel, ids: torch.Tensor, targets: list[int]) -> np.ndarray:
    """G[t, k]: length of the gradient of the loss at position t with respect to the input at k.

    A large value means: change the character at k, and the prediction at t changes a lot.
    Zero above the diagonal, because a prediction cannot depend on characters not yet read.
    """
    x = F.one_hot(ids, model.vocab_size).float().requires_grad_()
    logits, _ = model.forward_one_hot(x[None])
    rows = []
    for t in targets:
        loss = F.cross_entropy(logits[0, t : t + 1], ids[t + 1 : t + 2])
        (grad,) = torch.autograd.grad(loss, x, retain_graph=True)  # (T, vocab)
        rows.append(grad.norm(dim=1).numpy())
    return np.array(rows)


def preset(
    text: str, index: int, chars: list[str], models: dict, val_text: str
) -> tuple[dict, dict, dict]:
    assert text in val_text, f"preset {text!r} is not in the validation text"
    lookup = {ch: i for i, ch in enumerate(chars)}
    ids = [lookup[ch] for ch in text]
    info = {"text": text, "length": len(text), "predictions": {}}
    hidden, influences = {}, {}
    for cell, model in models.items():
        states = numpy_states(cell, model, ids)  # (T, hidden)
        with torch.no_grad():
            logits, torch_states = model(torch.tensor([ids]))
        assert np.allclose(states, torch_states[0].numpy(), atol=1e-4), "NumPy and PyTorch disagree"
        probs = logits[0].softmax(-1)  # (T, vocab)
        top = probs.topk(TOP_K, dim=-1)
        info["predictions"][cell] = {
            "top_chars": [[chars[i] for i in row] for row in top.indices.tolist()],
            "top_probs": top.values,
            # probability given to the character that really came next (none after the last one)
            "p_next": [float(probs[t, ids[t + 1]]) for t in range(len(ids) - 1)],
        }
        hidden[f"{cell}/{index}"] = np.round(states * 127).astype(np.int8)
        ids_tensor = torch.tensor(ids)
        g = influence(model, ids_tensor, list(range(len(ids) - 1)))  # (T - 1, T)
        influences[f"{cell}/{index}"] = g
    return info, hidden, influences


def fading(models: dict, val_ids: torch.Tensor) -> dict:
    """Influence of the character d steps back on the last prediction, relative to d = 0."""
    starts = torch.linspace(0, len(val_ids) - FADING_LENGTH - 2, FADING_WINDOWS).long().tolist()
    out = {
        "windows": FADING_WINDOWS,
        "length": FADING_LENGTH,
        "distance": list(range(FADING_LENGTH - 1)),
    }
    for cell, model in models.items():
        ratios = []
        for start in starts:
            ids = val_ids[start : start + FADING_LENGTH]
            g = influence(model, ids, [FADING_LENGTH - 2])[
                0
            ]  # last position that has a next character
            g = g[: FADING_LENGTH - 1][::-1]  # distance 0, 1, 2, ... back from the prediction
            ratios.append(g / g[0])
        out[cell] = np.exp(np.mean(np.log(np.array(ratios) + 1e-12), axis=0))  # geometric mean
    return out


def space_unit(model: training.CharModel, chars: list[str], val_ids: torch.Tensor) -> dict:
    """The hidden unit that best tells whether the character just read was a space.

    Nobody asked the network for such a unit. It is there because knowing that a
    word just ended helps to predict the next character.
    """
    ids = val_ids[:SPACE_UNIT_CHARS]
    with torch.no_grad():
        _, hidden = model(ids[None])
    states = hidden[0].numpy()  # (SPACE_UNIT_CHARS, hidden)
    after_space = (ids == chars.index(" ")).numpy()
    centered = states - states.mean(axis=0)
    flag = after_space - after_space.mean()
    correlation = (centered * flag[:, None]).mean(axis=0) / (centered.std(axis=0) * flag.std())
    unit = int(np.abs(correlation).argmax())
    flips = states[after_space].mean(axis=0) * states[~after_space].mean(axis=0) < 0
    return {
        "unit": unit,
        "correlation": float(correlation[unit]),
        "mean_after_space": float(states[after_space, unit].mean()),
        "mean_elsewhere": float(states[~after_space, unit].mean()),
        "n_chars": SPACE_UNIT_CHARS,
        "n_tracking": int(((np.abs(correlation) > 0.5) & flips).sum()),
    }


def sample(model: training.CharModel, chars: list[str], generator: torch.Generator) -> str:
    """Let a model write: feed it "\\n", draw the next character from its probabilities, repeat."""
    ids = [chars.index("\n")]
    with torch.no_grad():
        for _ in range(SAMPLE_LENGTH):
            logits, _ = model(torch.tensor([ids]))
            ids.append(int(torch.multinomial(logits[0, -1].softmax(-1), 1, generator=generator)))
    return "".join(chars[i] for i in ids[1:])


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    seed_everything(SEED)
    checkpoint = load_checkpoint()
    chars, _, val_ids = training.load_text()
    val_text = "".join(chars[i] for i in val_ids.tolist())
    models = load_models(checkpoint)
    presets, hidden, influences = [], {}, {}
    for index, text in enumerate(PRESETS):
        info, h, g = preset(text, index, chars, models, val_text)
        presets.append(info)
        hidden.update(h)
        influences.update(g)
    summary = {}
    for cell, model in models.items():
        log = checkpoint["models"][cell]["log"]
        summary[cell] = {
            "name": CELL_NAMES[cell],
            "n_parameters": sum(p.numel() for p in model.parameters()),
            "val_loss": log["val_loss"][-1],
            "curve": {"step": log["step"], "val_loss": log["val_loss"]},
            "sample": sample(model, chars, torch.Generator().manual_seed(SEED)),
            "space_unit": space_unit(model, chars, val_ids),
        }
    return {
        "models": {
            "chars": chars,
            "hidden_size": training.HIDDEN_SIZE,
            "steps": training.STEPS,
            "cells": summary,
            "presets": presets,
        },
        "hidden": hidden,
        "influence": influences,
        "fading": fading(models, val_ids),
    }


def main() -> None:
    out = build()
    write_json(LESSON, "models", out["models"], seed=SEED, digits=4)
    write_tensors(LESSON, "hidden", out["hidden"], dtype="int8", seed=SEED, meta={"scale": 127})
    write_tensors(LESSON, "influence", out["influence"], seed=SEED)
    write_json(LESSON, "fading", out["fading"], seed=SEED, digits=4)
    print(f"wrote 6 files for {LESSON}")
    for cell, info in out["models"]["cells"].items():
        reach = out["fading"][cell]
        print(
            f"  {cell:5s} {info['n_parameters']:6,} parameters  validation loss {info['val_loss']:.3f}  "
            f"influence left 5 / 10 / 20 / 40 characters back: "
            f"{reach[5]:.3f} / {reach[10]:.4f} / {reach[20]:.5f} / {reach[40]:.6f}"
        )
        print(f"        sample: {info['sample'][:70]!r}")


if __name__ == "__main__":
    main()
