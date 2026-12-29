"""Export the data that the "Position" page shows.

    uv run python -m lessons.m04_transformer.l03_position.export

Writes to web/public/data/m04_transformer/l03_position/. Running it twice gives identical files.

* ``sinusoidal.json``: the sinusoidal encoding for 64 positions and 32 dimensions.
* ``rope.json``: one query and one key rotated to every position from 0 to 31, and their scores.
* ``similarity.json``: how similar positions are to each other, for a sinusoidal table and for
  the table GPT-2 learned (needs the model, about 550 MB, downloaded on the first run).
* ``experiment.json``: accuracy curves of four tiny models trained with and without positions
  (about 10 seconds of training on a CPU).
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l03_position import experiment
from lessons.m04_transformer.l03_position.gpt2_positions import (
    MODEL_ID,
    cosine_similarity,
    gpt2_position_table,
)
from lessons.m04_transformer.l03_position.position import frequencies, rope, sinusoidal_encoding

LESSON = "m04_transformer/l03_position"
SEED = 0

N_POSITIONS, D_MODEL = 64, 32  # the sinusoidal picture
ROPE_POSITIONS, ROPE_D_HEAD = 32, 8  # the rotation view: 4 pairs of dimensions
ROPE_BASE = 100.0  # a small base so that all four pairs turn visibly within 32 positions
SIMILARITY_POSITIONS = 64


def build_sinusoidal() -> dict:
    return {
        "n_positions": N_POSITIONS,
        "d_model": D_MODEL,
        "frequencies": frequencies(D_MODEL),
        "encoding": sinusoidal_encoding(N_POSITIONS, D_MODEL),
    }


def build_rope() -> dict:
    """A query and a key, each rotated to every position, and the score for every pair of positions.

    The two vectors are hand-made so that the picture is readable. Every pair of the query has
    length 1 and points along the first axis. The key is the same vector turned by one position's
    worth of rotation, which makes the score highest when the key sits exactly one step before
    the query: a "look at the previous token" head, as a trained model could build it.
    """
    q = np.tile([1.0, 0.0], ROPE_D_HEAD // 2)[None, :]  # (1, 8)
    k = rope(q, np.array([1]), ROPE_BASE)  # (1, 8)
    positions = np.arange(ROPE_POSITIONS)
    q_rotated = rope(np.repeat(q, ROPE_POSITIONS, axis=0), positions, ROPE_BASE)  # (32, 8)
    k_rotated = rope(np.repeat(k, ROPE_POSITIONS, axis=0), positions, ROPE_BASE)  # (32, 8)
    # Contribution of each pair of dimensions to the dot product, for every (query pos, key pos).
    per_pair = (
        q_rotated[:, None, 0::2] * k_rotated[None, :, 0::2]
        + q_rotated[:, None, 1::2] * k_rotated[None, :, 1::2]
    )  # (32, 32, 4)
    return {
        "n_positions": ROPE_POSITIONS,
        "d_head": ROPE_D_HEAD,
        "base": ROPE_BASE,
        "frequencies": frequencies(ROPE_D_HEAD, ROPE_BASE),
        "q": q[0],
        "k": k[0],
        "q_rotated": q_rotated,
        "k_rotated": k_rotated,
        "pair_scores": per_pair,
        "scores": per_pair.sum(axis=-1),  # (32, 32) the full dot product
    }


def build_similarity() -> dict:
    learned = gpt2_position_table()
    n = SIMILARITY_POSITIONS
    return {
        "n_positions": n,
        "d_model": learned.shape[1],
        "model": MODEL_ID,
        "sinusoidal": cosine_similarity(sinusoidal_encoding(n, learned.shape[1])),
        "learned": cosine_similarity(learned[:n]),
    }


def build_experiment() -> dict:
    return {
        "task": "output the previous token",
        "n_tokens": experiment.N_TOKENS,
        "vocab": experiment.VOCAB,
        "d_model": experiment.D_MODEL,
        "runs": experiment.run(),
    }


def export_offline() -> None:
    """Everything that needs no download."""
    write_json(LESSON, "sinusoidal", build_sinusoidal(), seed=SEED, digits=4)
    write_json(LESSON, "rope", build_rope(), seed=SEED, digits=4, meta={"kind": "illustrative"})
    write_json(LESSON, "experiment", build_experiment(), seed=SEED, digits=4)


def export_gpt2() -> None:
    write_json(
        LESSON,
        "similarity",
        build_similarity(),
        seed=SEED,
        digits=3,
        meta={"kind": "real", "model": MODEL_ID},
    )


def main() -> None:
    seed_everything(SEED)
    export_offline()
    export_gpt2()
    print(f"Exported data for {LESSON}")


if __name__ == "__main__":
    main()
