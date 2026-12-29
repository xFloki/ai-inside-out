"""Export the data that the "The transformer block" page shows.

    uv run python -m lessons.m04_transformer.l04_transformer_block.export

Writes to web/public/data/m04_transformer/l04_transformer_block/. Running it twice gives identical files.

* ``block.json``: how many parameters each part of a GPT-2 small block has.
* ``stream.json``: the residual stream of GPT-2 small on four sentences: its size at every depth,
  what attention and the MLP of every block wrote into it, and what the model would predict if it
  stopped after each block. Needs the model (about 550 MB, downloaded on the first run).
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l04_transformer_block.gpt2_stream import (
    MODEL_ID,
    SENTENCES,
    GPT2Stream,
    trace,
)
from lessons.m04_transformer.l04_transformer_block.transformer_block import parameter_breakdown

LESSON = "m04_transformer/l04_transformer_block"
SEED = 0
GPT2_SMALL = {"d_model": 768, "n_head": 12, "n_layer": 12}


def build_block() -> dict:
    return {
        **GPT2_SMALL,
        "parameters": parameter_breakdown(GPT2_SMALL["d_model"], GPT2_SMALL["n_head"]),
    }


def build_stream() -> dict:
    model = GPT2Stream()
    sentences = [{"id": sid, "text": text, **trace(model, text)} for sid, text in SENTENCES]
    return {"model": MODEL_ID, "n_layer": len(model.blocks), "sentences": sentences}


def export_block() -> None:
    write_json(LESSON, "block", build_block(), seed=SEED)


def export_gpt2() -> None:
    write_json(
        LESSON,
        "stream",
        build_stream(),
        seed=SEED,
        digits=3,
        meta={"kind": "real", "model": MODEL_ID},
    )


def main() -> None:
    seed_everything(SEED)
    export_block()
    export_gpt2()
    print(f"Exported data for {LESSON}")


if __name__ == "__main__":
    main()
