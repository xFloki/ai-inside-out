"""Read what is inside a weight file without downloading it.

    uv run python -m lessons.m04_transformer.l09_read_a_model.weight_file Qwen/Qwen3-0.6B

A ``.safetensors`` file starts with a table of contents: the name, the shape and the number type
of every matrix. Asking for those first kilobytes is enough to see what a model is made of.
"""

from __future__ import annotations

import json
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path
from urllib.error import HTTPError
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
    ("ngram", "ngram_embedding", "Pair table"),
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
        group = groups.setdefault(key, {"id": key, "label": label, "numbers": 0, "largest": tensor})
        group["numbers"] += size
        if math.prod(tensor["shape"]) > math.prod(group["largest"]["shape"]):
            group["largest"] = tensor
    order = sorted(groups.values(), key=lambda g: -g["numbers"])
    return {
        "repo": file["repo"],
        "released": file["released"],
        "config": file["config"],
        "groups": order,
        "total": sum(g["numbers"] for g in order),
    }


def all_contents(repo: str) -> dict:
    """The matrices of a model on Hugging Face, also when its weights are split over many files."""
    root = f"https://huggingface.co/{repo}/resolve/main/"
    try:
        with urlopen(root + "model.safetensors.index.json", timeout=30) as answer:
            files = sorted(set(json.loads(answer.read())["weight_map"].values()))
    except HTTPError:  # a small model has one file and no index
        files = ["model.safetensors"]
    found: dict = {}
    for file in files:
        found |= table_of_contents(root + file)
    found.pop("__metadata__", None)
    return found


def fold(contents: dict) -> list[dict]:
    """One row for matrices that differ only in a number, such as the block they belong to."""
    rows = Counter(
        (re.sub(r"(?<=[._])\d+(?=\.)", "N", name), tuple(m["shape"]))
        for name, m in contents.items()
    )
    return [{"name": name, "shape": list(shape), "count": n} for (name, shape), n in rows.items()]


def main(repo: str) -> None:
    contents = all_contents(repo)
    rows = sorted(fold(contents), key=lambda r: -r["count"] * math.prod(r["shape"]))
    for row in rows[:12]:
        print(
            f"{row['count'] * math.prod(row['shape']):>14,}  {row['count']:>4} × {row['shape']}  {row['name']}"
        )
    total = sum(math.prod(m["shape"]) for m in contents.values())
    print(f"{total:>14,}  in {len(contents):,} matrices")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "Qwen/Qwen3-0.6B")
