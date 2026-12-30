"""Export the data that the "Learning from the prompt" page shows.

    uv run python -m lessons.m05_llms.l10_learning_from_the_prompt.export

Writes to web/public/data/m05_llms/l10_learning_from_the_prompt/. Running it twice gives identical
files. Needs GPT-2 small and Qwen3 0.6B (about 2 GB, downloaded on the first run) and takes about
8 minutes on 4 CPU cores, most of it the few-shot prompts.

* ``few_shot.json``: how many of 60 words Qwen3 0.6B sorts correctly after 0 to 32 examples.
* ``copy.json``: a two-layer attention model during training: its loss, and where each layer looks
  in one test string. The loss of a one-layer model next to it.
* ``gpt2.json``: the copying score of the 144 heads of GPT-2, and the effect of switching some off.
"""

from __future__ import annotations

import sys

import torch

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l10_learning_from_the_prompt import copy_model, few_shot, gpt2_heads

LESSON = "m05_llms/l10_learning_from_the_prompt"
SEED = 0
CHECKPOINTS = (0, 50, 100, 125, 150, 160, 170, 180, 190, 200, 225, 250, 300, 400, 600, 1000)
EXAMPLE = "k7q2mw" * 4  # 24 letters: a string of 6, four times
HEADS_OFF = (0, 1, 2, 4, 8, 16)
N_RANDOM = 5


def build_copy(checkpoints=CHECKPOINTS) -> dict:
    ids, period = copy_model.test_strings()
    shown = copy_model.to_ids(EXAMPLE)[None]
    out: dict = {
        "example": EXAMPLE,
        "period": 6,
        "steps": list(checkpoints),
        "blind_loss": float(torch.log(torch.tensor(float(copy_model.N_VOCAB)))),
    }
    for n_layer in (1, 2):
        rows: list[dict] = []

        def record(step: int, model: copy_model.CopyModel, rows=rows, n_layer=n_layer) -> None:
            if step not in checkpoints:
                return
            row: dict = vars(copy_model.evaluate(model, ids, period))
            if n_layer == 2:
                with torch.no_grad():
                    logits, attention = model(shown)
                probs = logits[0].softmax(-1)
                row |= {
                    "attention": [w[0] for w in attention],
                    "guess": [copy_model.ALPHABET[i] for i in probs.argmax(-1)],
                    "p_guess": probs.max(-1).values,
                }
            rows.append(row)

        model = copy_model.train(n_layer, max(checkpoints), seed=SEED, on_step=record)
        out["one_layer" if n_layer == 1 else "two_layers"] = rows
    out["without"] = [
        vars(copy_model.evaluate(model, ids, period, switched_off=layer)) for layer in (0, 1)
    ]
    return out


def build_gpt2(model, heads_off=HEADS_OFF, n_random: int = N_RANDOM) -> dict:
    rng = torch.Generator().manual_seed(SEED)
    ids = gpt2_heads.random_tokens_twice(model.config.vocab_size, model.config.vocab_size - 1, rng)
    scores = gpt2_heads.induction_scores(model, ids)
    best = gpt2_heads.ranked(scores)
    others = best[max(heads_off) :]
    back = gpt2_heads.previous_scores(model, ids)
    back_heads = gpt2_heads.ranked(back)[:8]
    # Five random orders of the heads that are not among the 16 best copiers.
    orders = [
        [others[i] for i in torch.randperm(len(others), generator=rng)[: max(heads_off)].tolist()]
        for _ in range(n_random)
    ]
    return {
        "scores": scores,
        "heads_off": list(heads_off),
        "best": best[: max(heads_off)],
        "random": orders,
        "off_best": [gpt2_heads.copy_scores(model, ids, best[:n]) for n in heads_off],
        "off_random": [
            [gpt2_heads.copy_scores(model, ids, order[:n]) for n in heads_off] for order in orders
        ],
        "one_back": {
            "head": back_heads[0],
            "score": back[back_heads[0]],
            "without_eight": gpt2_heads.copy_scores(model, ids, back_heads),
        },
    }


def build_few_shot(model, tokenizer) -> dict:
    return {
        "model": few_shot.MODEL_ID,
        "shots": list(few_shot.SHOTS),
        "labels": few_shot.LABELS,
        "results": {
            name: [few_shot.accuracy(model, tokenizer, name, k) for k in few_shot.SHOTS]
            for name in few_shot.LABELS
        },
    }


def main(only: str | None = None) -> None:
    seed_everything(SEED)
    if only in (None, "copy"):
        print("wrote", write_json(LESSON, "copy", build_copy(), seed=SEED, digits=3))
    if only in (None, "gpt2"):
        print("wrote", write_json(LESSON, "gpt2", build_gpt2(gpt2_heads.load_gpt2()), seed=SEED))
    if only in (None, "few_shot"):
        data = build_few_shot(*few_shot.load_model())
        print("wrote", write_json(LESSON, "few_shot", data, seed=SEED))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
