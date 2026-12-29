"""Write the numbers behind the opened model on the landing page.

    uv run python -m lessons.m04_transformer.l01_attention_intuition.export_opened

Writes web/public/data/m04_transformer/l01_attention_intuition/opened.json: for the sentence about
the animal, the first numbers of every token's vector as it enters GPT-2's first block, and one
corner of a weight matrix. The attention weights and next-token guesses the page also draws are in
``sentences.json`` and in lesson l02's ``gpt2_layer.json``.
"""

from __future__ import annotations

import torch

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l01_attention_intuition.gpt2_traces import (
    MODEL_ID,
    SENTENCES,
    START,
    load_gpt2,
)

LESSON = "m04_transformer/l01_attention_intuition"
SEED = 0
DIMS = 10
WEIGHT_ROWS, WEIGHT_COLS = 5, 7


def main() -> None:
    seed_everything(SEED)
    model, tokenizer = load_gpt2()
    text = next(s.text for s in SENTENCES if s.id == "animal")
    ids = tokenizer(START + text, return_tensors="pt").input_ids
    with torch.no_grad():
        # What enters the first block: token vector plus position vector. (tokens, d_model)
        vectors = model(ids, output_hidden_states=True).hidden_states[0][0]
    # GPT-2 stores this matrix as (inputs, outputs).
    weights = model.transformer.h[0].mlp.c_fc.weight.detach()
    write_json(
        LESSON,
        "opened",
        {
            "d_model": vectors.shape[1],
            "parameters": sum(p.numel() for p in model.parameters()),
            # Without the start token, as the page shows the words only.
            "vectors": vectors[1:, :DIMS].tolist(),
            "weights": weights[:WEIGHT_ROWS, :WEIGHT_COLS].tolist(),
        },
        seed=SEED,
        digits=3,
        meta={"kind": "real", "model": MODEL_ID},
    )
    print(f"Exported opened.json for {LESSON}")


if __name__ == "__main__":
    main()
