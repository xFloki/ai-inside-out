"""Export the data that the "Reading a real model" page shows.

    uv run python -m lessons.m04_transformer.l09_read_a_model.export

Writes to web/public/data/m04_transformer/l09_read_a_model/. Runs offline in under a second: the
configurations and the list of matrices were copied from Hugging Face on 30 December 2026 and live
next to this file. Running it twice gives identical files.

* ``models.json``: four configurations, their parameters part by part, and what the file holds.
* ``qwen4.json``: the 56.8 billion numbers of Qwen4-35B-A3B, grouped by what they do.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m04_transformer.l09_read_a_model import count
from lessons.m04_transformer.l09_read_a_model.weight_file import qwen4_groups

LESSON = "m04_transformer/l09_read_a_model"


def build_models() -> list[dict]:
    out = []
    for name, model in count.MODELS.items():
        by_part = count.parts(name)
        out.append(
            {
                "id": name,
                "repo": model["repo"],
                "released": model["released"],
                "config": model["config"],
                "parts": by_part,
                "total": sum(by_part.values()),
                "in_file": model["numbers_in_file"],
                "left_over": count.left_over(name),
                "used_per_token": count.used_per_token(name),
                "cache_bytes_per_token": count.cache_bytes_per_token(name),
            }
        )
    return out


def main() -> None:
    # Counts are exact: keep every digit.
    print("wrote", write_json(LESSON, "models", build_models(), digits=None))
    print("wrote", write_json(LESSON, "qwen4", qwen4_groups(), digits=None))


if __name__ == "__main__":
    main()
