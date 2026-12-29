"""Measure what the trained GPT learned, on text it never saw during training.

Two questions, answered with averages over held-out windows:

* **Where does each attention head look?** For every head, how much of its attention goes to
  the character 0, 1, 2, ... positions back, and how much goes to line breaks.
* **Where does the prediction form?** After every sublayer, send the residual stream straight
  to the output and score that early guess against the real next character.

Run it on the trained model:

    uv run python -m lessons.m04_transformer.l05_build_a_gpt.anatomy
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import make_rng
from lessons.m04_transformer.l05_build_a_gpt.inference import (
    Params,
    early_readout,
    forward,
    load_exported,
)

MAX_OFFSET = 4  # report attention to the current character and to the 4 before it
WINDOWS = 40
SEED = 0
DIGITS = 4  # the measurements are rounded once, here, so every reader sees the same numbers


# region: attention_by_offset
def attention_by_offset(attention: np.ndarray, max_offset: int = MAX_OFFSET) -> np.ndarray:
    """Average attention to the character ``k`` positions back, for k = 0..max_offset.

    attention: (n_head, T, T), row t is how position t spreads its attention over 0..t.
    Returns (n_head, max_offset + 1). Positions that have fewer than ``max_offset`` characters
    behind them are left out, so every offset is averaged over the same rows.
    """
    T = attention.shape[-1]
    rows = np.arange(max_offset, T)
    return np.stack(
        [attention[:, rows, rows - k].mean(axis=-1) for k in range(max_offset + 1)], axis=-1
    )


# endregion


def attention_to(
    attention: np.ndarray, is_target: np.ndarray, first: int = MAX_OFFSET
) -> np.ndarray:
    """Average share of attention that lands on the positions marked in ``is_target`` (T,)."""
    return attention[:, first:, is_target].sum(axis=-1).mean(axis=-1)  # (n_head,)


# region: readout_scores
def readout_scores(
    params: Params, trace: dict, targets: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Score the early guess at every stop of the residual stream.

    Returns (loss, accuracy), each of shape (1 + 2 * n_layer,): the embedding first, then the
    stream after each attention sublayer and each MLP.
    """
    probs = early_readout(params, trace)  # (stops, T, V)
    positions = np.arange(len(targets))
    loss = -np.log(probs[:, positions, targets]).mean(axis=-1)
    accuracy = (probs.argmax(axis=-1) == targets).mean(axis=-1)
    return loss, accuracy


# endregion


def stop_labels(n_layer: int) -> list[str]:
    labels = ["embedding"]
    for layer in range(1, n_layer + 1):
        labels += [f"block {layer} attention", f"block {layer} MLP"]
    return labels


def measure(
    params: Params, ids: np.ndarray, n_head: int, newline_id: int, windows: int = WINDOWS
) -> dict:
    """Both measurements, averaged over ``windows`` fixed windows of ``ids``."""
    block_size = params["wpe.weight"].shape[0]
    n_layer = sum(1 for key in params if key.endswith("ln1.weight"))
    starts = make_rng(SEED).integers(0, len(ids) - block_size - 1, size=windows)

    offsets = np.zeros((n_layer, n_head, MAX_OFFSET + 1))
    newline = np.zeros((n_layer, n_head))
    loss = np.zeros(1 + 2 * n_layer)
    accuracy = np.zeros(1 + 2 * n_layer)
    newline_rate = 0.0
    for start in starts:
        window = ids[start : start + block_size]
        targets = ids[start + 1 : start + block_size + 1]
        trace = forward(params, window, n_head)
        for layer, record in enumerate(trace["layers"]):
            offsets[layer] += attention_by_offset(record["attention"])
            newline[layer] += attention_to(record["attention"], window == newline_id)
        window_loss, window_accuracy = readout_scores(params, trace, targets)
        loss += window_loss
        accuracy += window_accuracy
        newline_rate += float((window == newline_id).mean())

    def share(value: float) -> float:
        return round(float(value) / windows, DIGITS)

    return {
        "windows": int(windows),
        "window_length": int(block_size),
        "newline_rate": share(newline_rate),
        "offsets": list(range(MAX_OFFSET + 1)),
        "heads": [
            {
                "layer": layer + 1,
                "head": head + 1,
                "by_offset": [share(value) for value in offsets[layer, head]],
                "to_newline": share(newline[layer, head]),
            }
            for layer in range(n_layer)
            for head in range(n_head)
        ],
        "stops": [
            {"label": label, "loss": share(loss[i]), "accuracy": share(accuracy[i])}
            for i, label in enumerate(stop_labels(n_layer))
        ],
    }


def report(result: dict) -> str:
    """The measurements as the text that ``main`` prints (and that the README shows)."""
    lines = [
        f"Averages over {result['windows']} held-out windows of {result['window_length']} characters",
        "",
        "Where each head looks (share of its attention)",
        "head            itself   1 back   2 back   3 back   4 back   line breaks",
    ]
    for head in result["heads"]:
        shares = "".join(f"{share:9.0%}" for share in head["by_offset"])
        name = f"block {head['layer']} head {head['head']}"
        lines.append(f"{name}{shares}{head['to_newline']:14.0%}")
    lines += [
        f"(line breaks are {result['newline_rate']:.1%} of the characters)",
        "",
        "If the model stopped early: loss and accuracy of the guess at each stop",
    ]
    for stop in result["stops"]:
        lines.append(f"{stop['label']:<18} loss {stop['loss']:.2f}   right {stop['accuracy']:.0%}")
    return "\n".join(lines)


def main() -> None:
    from lessons.m04_transformer.l05_build_a_gpt.data import load_corpus

    params, info = load_exported("final")
    tokenizer, _, val_ids = load_corpus()
    print(report(measure(params, val_ids, info["config"]["n_head"], tokenizer.encode("\n")[0])))


if __name__ == "__main__":
    main()
