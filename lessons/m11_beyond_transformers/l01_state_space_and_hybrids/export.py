"""Export the data that the "State-space models and hybrids" page shows.

    uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.export

Writes memory.json and tracker.json to
web/public/data/m11_beyond_transformers/l01_state_space_and_hybrids/. It trains two tiny models
on the way (about a minute). Running it twice gives identical files.
"""

from __future__ import annotations

import torch

from lessons.common.export import write_json
from lessons.m11_beyond_transformers.l01_state_space_and_hybrids.experiment import (
    EVENTS,
    KEYS,
    dungeon,
    evaluate,
    train,
)
from lessons.m11_beyond_transformers.l01_state_space_and_hybrids.ssm import (
    MIXES,
    SHAPE,
    cache_numbers,
    model_gigabytes,
    state_numbers,
)

LESSON = "m11_beyond_transformers/l01_state_space_and_hybrids"
SEED = 0
LENGTHS = [2**i for i in range(7, 21)]  # 128 to 1,048,576 tokens


def build_memory() -> dict:
    n_layer = SHAPE["n_layer"]
    return {
        "shape": SHAPE,
        "attention_numbers_per_token": cache_numbers(1, SHAPE["n_kv_head"], SHAPE["d_head"]),
        "state_numbers": state_numbers(SHAPE["d_model"], SHAPE["n_state"]),
        "lengths": LENGTHS,
        "mixes": [
            {
                "name": name,
                "n_attention": k,
                "gigabytes": [model_gigabytes(n, k, n_layer - k) for n in LENGTHS],
            }
            for name, k in MIXES.items()
        ],
    }


@torch.no_grad()
def trace(model, events: torch.Tensor) -> dict:
    """What the model believes after every event, and what each memory slot keeps."""
    logits, keep = model(events)
    slots = keep[0].flatten(1)  # (T, 64): the share every slot keeps at every event
    slots = slots[:, slots.mean(0).argsort(descending=True)]
    # What is left of the last key in the slot that holds it best.
    left, share = [], torch.ones(slots.shape[1])
    for event, kept in zip(events[0], slots, strict=True):
        share = torch.ones_like(share) if event < len(KEYS) else share * kept
        left.append(share.max())
    left = torch.stack(left)
    return {"beliefs": logits.softmax(-1)[0], "keep": slots.round(decimals=3), "left": left}


def build_tracker(steps: int | None = None) -> dict:
    options = {} if steps is None else {"steps": steps}
    models = {"plain": train(False, **options), "selective": train(True, **options)}
    # One stream that shows both halves of the job: replace the key often, then hold one for long.
    streams, answers = dungeon(400, torch.Generator().manual_seed(3))
    pick = max(range(len(streams)), key=lambda i: final_wait(streams[i]))
    stream = streams[pick : pick + 1]
    return {
        "events": EVENTS,
        "n_keys": len(KEYS),
        "stream": stream[0],
        "answer": answers[pick],
        "models": {
            name: {
                "n_params": sum(p.numel() for p in model.parameters()),
                **evaluate(model),
                **trace(model, stream),
            }
            for name, model in models.items()
        },
    }


def final_wait(stream: torch.Tensor) -> int:
    """Events after the last key, for streams that show at least three different keys."""
    keys = stream < len(KEYS)
    if len(stream[keys].unique()) < 3:
        return 0
    return len(stream) - 1 - int(keys.nonzero().max())


def main() -> None:
    torch.set_num_threads(1)  # the last digits depend on it
    for name, data in (("memory", build_memory()), ("tracker", build_tracker())):
        print(f"wrote {write_json(LESSON, name, data, seed=SEED)}")


if __name__ == "__main__":
    main()
