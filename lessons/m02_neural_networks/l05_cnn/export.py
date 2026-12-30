"""Export the data that the "Convolutional networks" page shows.

    uv run python -m lessons.m02_neural_networks.l05_cnn.export

Reads the checkpoint written by `train.py` (and trains first if there is none,
about half a minute). Writes to web/public/data/m02_neural_networks/l05_cnn/:

* ``weights.bin`` + ``weights.tensors.json``: the trained network, 9,098 numbers.
  The page runs it in the browser on whatever you draw;
* ``samples.json``: test digits the page offers as examples, and three the
  network gets wrong;
* ``training.json``: the loss curve, test accuracy per epoch, and accuracy when
  the test digits are shifted sideways;
* ``filters.json``: the two hand-made filters and the 5x5 example of the Intuition section;
* ``reference.json``: logits and activation sums for three digits at full
  precision, which the browser port of the network is tested against;
* ``transfer.json``: accuracy on five new digits from a few examples, with and without reusing a
  network that knows the other five (about two minutes).

Running it twice gives identical files.
"""

from __future__ import annotations

import numpy as np
import torch

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l05_cnn import train as training
from lessons.m02_neural_networks.l05_cnn import transfer
from lessons.m02_neural_networks.l05_cnn.conv import (
    HORIZONTAL_EDGE,
    VERTICAL_EDGE,
    edge_example,
)
from lessons.m02_neural_networks.l05_cnn.model import (
    CHANNELS,
    SmallCNN,
    count_parameters,
    forward_numpy,
    to_numpy_weights,
)

LESSON = "m02_neural_networks/l05_cnn"
SEED = 0
SAMPLES_PER_DIGIT = 2
N_MISTAKES = 3
SHIFTS = [0, 1, 2, 3, 4, 5, 6]
REFERENCE_SAMPLES = 3


def load_checkpoint() -> dict:
    path = training.checkpoint_path()
    if not path.exists():
        training.main()
    return torch.load(path)


@torch.no_grad()
def predict_all(model: SmallCNN, x: torch.Tensor) -> torch.Tensor:
    """Probabilities for a whole dataset: (N, 10)."""
    return torch.cat([model(x[i : i + 1000]).softmax(1) for i in range(0, len(x), 1000)])


def pick_samples(probs: torch.Tensor, data: dict[str, torch.Tensor]) -> dict:
    """The first test images of each digit, and the mistakes the network is most sure about."""
    pixels = (data["x_test"][:, 0] * 255).round().to(torch.uint8)  # (N, 28, 28)
    labels = data["y_test"]
    predicted = probs.argmax(1)

    def entry(i: int) -> dict:
        return {
            "index": i,
            "label": int(labels[i]),
            "predicted": int(predicted[i]),
            "confidence": float(probs[i].max()),
            "pixels": pixels[i].flatten().tolist(),
        }

    examples = []
    for digit in range(10):
        correct = ((labels == digit) & (predicted == digit)).nonzero().flatten()
        examples += [entry(int(i)) for i in correct[:SAMPLES_PER_DIGIT]]
    wrong = (predicted != labels).nonzero().flatten()
    most_sure = wrong[probs[wrong].max(1).values.argsort(descending=True)][:N_MISTAKES]
    return {
        "size": 28,
        "examples": examples,
        "mistakes": [entry(int(i)) for i in most_sure],
        "n_test": len(labels),
        "n_wrong": len(wrong),
    }


@torch.no_grad()
def shift_accuracy(model: SmallCNN, data: dict[str, torch.Tensor]) -> list[dict]:
    """Test accuracy when every digit is moved to the right by a number of pixels."""
    out = []
    for shift in SHIFTS:
        x = torch.roll(data["x_test"], shifts=shift, dims=3)
        x[..., :shift] = 0.0  # ink pushed off the right edge is gone, not back on the left
        accuracy = (predict_all(model, x).argmax(1) == data["y_test"]).float().mean().item()
        out.append({"shift": shift, "accuracy": accuracy})
    return out


def reference(weights: dict[str, np.ndarray], samples: dict) -> list[dict]:
    """What the from-scratch NumPy forward pass gives for a few digits, at full precision."""
    out = []
    for sample in samples["examples"][:: len(samples["examples"]) // REFERENCE_SAMPLES][
        :REFERENCE_SAMPLES
    ]:
        image = np.array(sample["pixels"], dtype=np.float64).reshape(28, 28) / 255.0
        acts = forward_numpy({k: v.astype(np.float64) for k, v in weights.items()}, image)
        out.append(
            {
                "index": sample["index"],
                "label": sample["label"],
                "logits": acts["logits"],
                "sums": {
                    name: float(acts[name].sum()) for name in ("conv1", "pool1", "conv2", "pool2")
                },
            }
        )
    return out


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    seed_everything(SEED)
    checkpoint = load_checkpoint()
    data = training.load_mnist()
    model = SmallCNN()
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    weights = to_numpy_weights(model)
    samples = pick_samples(predict_all(model, data["x_test"]), data)
    log = checkpoint["log"]
    example = edge_example()
    return {
        "weights": weights,
        "samples": samples,
        "training": {
            "n_parameters": count_parameters(model),
            "channels": list(CHANNELS),
            "epochs": training.EPOCHS,
            "batch_size": training.BATCH_SIZE,
            "learning_rate": training.LEARNING_RATE,
            "steps": checkpoint["steps"],
            "n_train": len(data["y_train"]),
            "n_test": len(data["y_test"]),
            "loss": {"step": log["step"], "value": log["loss"]},
            "test_accuracy": log["test_accuracy"],
            "shift_accuracy": shift_accuracy(model, data),
        },
        "filters": {
            "vertical_edge": VERTICAL_EDGE,
            "horizontal_edge": HORIZONTAL_EDGE,
            "example": example,
        },
        "reference": reference(weights, samples),
    }


def main() -> None:
    out = build()
    accuracy = out["training"]["test_accuracy"][-1]
    write_tensors(
        LESSON,
        "weights",
        out["weights"],
        seed=SEED,
        meta={"test_accuracy": round(accuracy, 4), "n_parameters": out["training"]["n_parameters"]},
    )
    write_json(LESSON, "samples", out["samples"], seed=SEED, digits=4)
    write_json(LESSON, "training", out["training"], seed=SEED, digits=4)
    write_json(LESSON, "filters", out["filters"], seed=SEED)
    write_json(LESSON, "reference", {"samples": out["reference"]}, seed=SEED, digits=None)
    write_json(LESSON, "transfer", {"rows": transfer.compare(training.load_mnist())}, digits=4)
    print(f"wrote 6 files for {LESSON}")
    print(
        f"  test accuracy {accuracy:.2%}, {out['samples']['n_wrong']} of 10,000 test digits wrong"
    )
    for row in out["training"]["shift_accuracy"]:
        print(f"  shifted {row['shift']} px: {row['accuracy']:.1%}")


if __name__ == "__main__":
    main()
