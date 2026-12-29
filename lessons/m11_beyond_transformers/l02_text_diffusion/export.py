"""Export the data that the "Text diffusion" page shows.

    uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.export

Writes runs.json, quality.json and reference.json to web/public/data/m11_beyond_transformers/l02_text_diffusion/,
from the weights that `train.py` left there. Running it twice gives identical files. About 1 minute.
"""

from __future__ import annotations

import torch

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l02_text_diffusion.diffusion import (
    LESSON,
    blank,
    load_model,
    share_correct,
    unmask,
    variety,
    write_left_to_right,
)
from lessons.m11_beyond_transformers.l02_text_diffusion.sentences import (
    ALPHABET,
    LENGTH,
    all_sentences,
    decode,
    encode,
)

SEED = 0
ROUNDS = (4, 11, 22, 44)
CURVE = (1, 2, 4, 8, 11, 16, 22, 30, 44)
N_RUNS = 4


def build_runs() -> dict:
    """The first few sentences each model writes. They are not picked: the mistakes stay in."""
    diffusion, left_to_right = load_model("diffusion"), load_model("left_to_right")
    by_rounds = {}
    for rounds in ROUNDS:
        seed_everything(SEED)
        history = unmask(diffusion, blank(N_RUNS), rounds)
        by_rounds[str(rounds)] = [
            {
                "frames": [decode(canvas[i].tolist()) for canvas in history],
                "correct": share_correct(history[-1][i : i + 1]) == 1,
            }
            for i in range(N_RUNS)
        ]
    seed_everything(SEED)
    lines = write_left_to_right(left_to_right, N_RUNS)
    return {
        "length": LENGTH,
        "alphabet": ALPHABET,
        "diffusion": by_rounds,
        "left_to_right": [
            {"text": decode(line.tolist()), "correct": share_correct(line[None]) == 1}
            for line in lines
        ],
    }


def build_quality(n: int = 1000) -> dict:
    """How many of n sentences are correct, for each number of rounds."""
    diffusion, left_to_right = load_model("diffusion"), load_model("left_to_right")
    seed_everything(SEED)
    lines = [unmask(diffusion, blank(n), rounds)[-1] for rounds in CURVE]
    twin = write_left_to_right(left_to_right, n)
    seed_everything(SEED)
    shuffled = unmask(diffusion, blank(n), LENGTH, surest_first=False)[-1]
    return {
        "n": n,
        "rounds": list(CURVE),
        "diffusion": [share_correct(line) for line in lines],
        "diffusion_variety": [variety(line) for line in lines],
        "left_to_right": share_correct(twin),
        "left_to_right_variety": variety(twin),
        "random_place": share_correct(shuffled),
        "random_place_variety": variety(shuffled),
        "n_sentences": len(all_sentences()),
        "n_params": sum(p.numel() for p in diffusion.parameters()),
    }


@torch.no_grad()
def build_reference() -> dict:
    """The model's answer on one half-hidden line, so a test can check the browser's copy of it."""
    text = "the ##### key opens the green ######"
    logits = load_model("diffusion")(torch.tensor(encode(text))[None])[0]
    return {"text": text, "positions": [4, 8, 34], "logits": logits[[4, 8, 34]]}


def main() -> None:
    for name, data in (
        ("runs", build_runs()),
        ("quality", build_quality()),
        ("reference", build_reference()),
    ):
        print(f"wrote {write_json(LESSON, name, data, seed=SEED)}")


if __name__ == "__main__":
    main()
