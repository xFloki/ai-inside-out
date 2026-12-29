"""Export the data that the "Self-attention" page shows.

    uv run python -m lessons.m04_transformer.l02_self_attention.export

Writes to web/public/data/m04_transformer/l02_self_attention/. Running it twice gives identical files.

* ``steps.json``: the small example, every intermediate matrix, with and without the causal mask.
* ``gpt2_layer.json``: the 12 heads of GPT-2 small's layer 4 on one sentence (needs the model,
  about 550 MB, downloaded on the first run).
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l02_self_attention.gpt2_heads import MODEL_ID, layer_attention
from lessons.m04_transformer.l02_self_attention.self_attention import (
    D_HEAD,
    D_MODEL,
    EXAMPLE_SEED,
    N_HEAD,
    causal_mask,
    multi_head_attention,
    small_example,
)

LESSON = "m04_transformer/l02_self_attention"


def build_steps() -> dict:
    """The small example with every intermediate matrix, masked and unmasked."""
    example = small_example()
    x, heads, w_o = example["x"], example["heads"], example["w_o"]
    mask = causal_mask(len(x))
    return {
        "tokens": example["tokens"],
        "d_model": D_MODEL,
        "n_head": N_HEAD,
        "d_head": D_HEAD,
        "x": x,
        "heads": heads,
        "w_o": w_o,
        "mask": mask,
        # Masked scores are -inf, which JSON cannot write: they are exported as null.
        "causal": multi_head_attention(x, heads, w_o, mask),
        "full": multi_head_attention(x, heads, w_o, None),
    }


def export_steps() -> None:
    write_json(
        LESSON, "steps", build_steps(), seed=EXAMPLE_SEED, digits=6, meta={"kind": "illustrative"}
    )


def export_gpt2() -> None:
    write_json(
        LESSON,
        "gpt2_layer",
        layer_attention(),
        seed=0,
        digits=3,
        meta={"kind": "real", "model": MODEL_ID},
    )


def main() -> None:
    seed_everything(0)
    export_steps()
    export_gpt2()
    print(f"Exported data for {LESSON}")


if __name__ == "__main__":
    main()
