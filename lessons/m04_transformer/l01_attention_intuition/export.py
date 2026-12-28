"""Write the data the lesson page shows.

    uv run python -m lessons.m04_transformer.l01_attention_intuition.export

Writes to web/public/data/m04_transformer/l01_attention_intuition/:

* ``toy.json``: the hand-made example of the Intuition section, computed by ``attention.py``.
* ``sentences.json``: the traced sentences, their tokens, GPT-2's next-token guesses, and the
  preset heads with the weight measured for each.
* ``attention.bin`` + ``attention.tensors.json``: GPT-2's attention weights for every sentence,
  one array of shape (12 layers, 12 heads, T, T) per sentence, as bytes (weight = byte / 255).

The GPT-2 part downloads the model (about 550 MB) on the first run and takes a few seconds on a CPU.
"""

from __future__ import annotations

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l01_attention_intuition.attention import toy_example
from lessons.m04_transformer.l01_attention_intuition.gpt2_traces import (
    MODEL_ID,
    PRESETS,
    SENTENCES,
    START,
    find_pair,
    load_gpt2,
    quantise,
    trace,
)

LESSON = "m04_transformer/l01_attention_intuition"
SEED = 0


def export_toy() -> None:
    write_json(LESSON, "toy", toy_example(), seed=SEED, meta={"kind": "illustrative"})


def export_gpt2() -> None:
    model, tokenizer = load_gpt2()
    traces = {s.id: trace(model, tokenizer, s.text) for s in SENTENCES}

    sentences = [
        {
            "id": s.id,
            "text": s.text,
            "note": s.note,
            "tokens": traces[s.id]["tokens"],
            "next": traces[s.id]["next"],
        }
        for s in SENTENCES
    ]
    presets = []
    for p in PRESETS:
        tokens = traces[p.sentence]["tokens"]
        source, target = find_pair(tokens, p.source, p.target)
        weight = traces[p.sentence]["attention"][p.layer, p.head, source, target]
        presets.append(
            {
                "id": p.id,
                "sentence": p.sentence,
                "layer": p.layer,
                "head": p.head,
                "source": source,
                "target": target,
                "weight": weight,
                "title": p.title,
                "note": p.note,
            }
        )

    n_layer, n_head = traces[SENTENCES[0].id]["attention"].shape[:2]
    model_info = {
        "model": MODEL_ID,
        "n_layer": n_layer,
        "n_head": n_head,
        "start_token": START,
    }
    write_json(
        LESSON,
        "sentences",
        {"model": model_info, "sentences": sentences, "presets": presets},
        seed=SEED,
        digits=3,
        meta={"kind": "real", "model": MODEL_ID},
    )
    write_tensors(
        LESSON,
        "attention",
        {s.id: quantise(traces[s.id]["attention"]) for s in SENTENCES},
        dtype="uint8",
        seed=SEED,
        meta={"kind": "real", "model": MODEL_ID, "scale": 255, "axes": "layer, head, from, to"},
    )


def main() -> None:
    seed_everything(SEED)
    export_toy()
    export_gpt2()
    print(f"Exported data for {LESSON}")


if __name__ == "__main__":
    main()
