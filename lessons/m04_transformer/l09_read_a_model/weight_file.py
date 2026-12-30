"""Read what is inside a weight file without downloading it.

    uv run python -m lessons.m04_transformer.l09_read_a_model.weight_file Qwen/Qwen3-0.6B

A ``.safetensors`` file starts with a table of contents: the name, the shape and the number type
of every matrix. Asking for those first kilobytes is enough to see what a model is made of.
"""

from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).parent


# region: header
def table_of_contents(url: str) -> dict:
    """Names and shapes of the matrices in one .safetensors file on the web."""

    def bytes_between(first: int, last: int) -> bytes:
        ask = Request(url, headers={"Range": f"bytes={first}-{last}"})
        with urlopen(ask, timeout=30) as answer:
            return answer.read()

    (length,) = struct.unpack("<Q", bytes_between(0, 7))  # the first 8 bytes: how long it is
    return json.loads(bytes_between(8, 7 + length))


# endregion

# Qwen4-35B-A3B, December 2026: which matrices belong together, first match wins.
GROUPS = (
    ("mtp", "mtp.", "Guessing ahead"),
    ("ngram", "ngram_embedding", "Pairs and triples"),
    ("experts", "mlp.experts", "Experts"),
    ("linear", "linear_attn", "Linear attention"),
    ("sparse", "self_attn", "Sparse attention"),
    ("tables", "embed_tokens", "Token tables"),
    ("tables", "lm_head", "Token tables"),
    ("vision", "visual", "Reading images"),
    ("rest", "", "The rest"),
)


def qwen4_groups() -> dict:
    """The matrices of Qwen4-35B-A3B, added up by what they do."""
    file = json.loads((HERE / "qwen4_tensors.json").read_text())
    groups: dict[str, dict] = {}
    for tensor in file["tensors"]:
        key, _, label = next(g for g in GROUPS if g[1] in tensor["name"])
        size = tensor["count"] * math.prod(tensor["shape"])
        group = groups.setdefault(
            key, {"id": key, "label": label, "numbers": 0, "largest": None, "largest_size": 0}
        )
        group["numbers"] += size
        if size > group["largest_size"]:
            group["largest_size"] = size
            group["largest"] = {k: tensor[k] for k in ("name", "shape", "count")}
    order = sorted(groups.values(), key=lambda g: -g["numbers"])
    return {
        "repo": file["repo"],
        "released": file["released"],
        "config": file["config"],
        "groups": order,
        "total": sum(g["numbers"] for g in order),
    }


def main(repo: str) -> None:
    url = f"https://huggingface.co/{repo}/resolve/main/model.safetensors"
    contents = table_of_contents(url)
    sizes = {k: math.prod(v["shape"]) for k, v in contents.items() if k != "__metadata__"}
    for name in list(sizes)[:8]:
        print(f"{sizes[name]:>13,}  {contents[name]['shape']}  {name}")
    print(f"{sum(sizes.values()):>13,}  in {len(sizes)} matrices")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "Qwen/Qwen3-0.6B")
