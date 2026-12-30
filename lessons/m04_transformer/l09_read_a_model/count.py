"""Count the parameters of a published model from its configuration file alone.

    uv run python -m lessons.m04_transformer.l09_read_a_model.count

``models.json`` holds the lines of four real ``config.json`` files that decide the size of the
model, and how many numbers its weight file holds. The count has to explain that number exactly.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent
MODELS: dict = json.loads((HERE / "models.json").read_text())
# GPT-2 is from 2019 and has its own names for the same things.
GPT2_NAMES = {
    "n_embd": "hidden_size",
    "n_layer": "num_hidden_layers",
    "n_head": "num_attention_heads",
    "n_positions": "max_position_embeddings",
}


def read(name: str) -> dict:
    """The configuration of a model, with GPT-2's names translated."""
    return {GPT2_NAMES.get(k, k): v for k, v in MODELS[name]["config"].items()}


# region: count
def count(c: dict) -> dict[str, int]:
    """Parameters of a model of 2025, part by part. None of its matrices has a bias."""
    d = c["hidden_size"]
    heads = c["num_attention_heads"]
    head = c.get("head_dim", d // heads)
    shared = c["num_key_value_heads"]  # key heads, and as many value heads

    queries_and_output = 2 * d * (heads * head)
    keys_and_values = 2 * d * (shared * head)
    if "num_experts" in c:
        mlp = c["num_experts"] * 3 * d * c["moe_intermediate_size"]
        mlp += c["num_experts"] * d  # the router: one score per expert
    else:
        mlp = 3 * d * c["intermediate_size"]  # SwiGLU: gate, up and down
    norms = 2 * d  # RMSNorm: before attention and before the MLP
    if c["model_type"].startswith("qwen3"):
        norms += 2 * head  # QK-norm: no line of the file mentions it

    layers = c["num_hidden_layers"]
    return {
        "token table": c["vocab_size"] * d,
        "attention": layers * (queries_and_output + keys_and_values),
        "mlp": layers * mlp,
        "norms": layers * norms + d,  # and one after the last block
        "output table": 0 if c["tie_word_embeddings"] else c["vocab_size"] * d,
    }


# endregion


def count_gpt2(c: dict) -> dict[str, int]:
    """The same count with the parts of 2019: positions to learn, biases, a plain MLP."""
    d, layers = c["hidden_size"], c["num_hidden_layers"]
    return {
        "token table": c["vocab_size"] * d,
        "positions": c["max_position_embeddings"] * d,
        "attention": layers * (4 * d * d + 4 * d),
        "mlp": layers * (2 * d * 4 * d + 5 * d),
        "norms": layers * 4 * d + 2 * d,  # LayerNorm: a scale and a bias per dimension
        "output table": 0,  # the token table is used again
    }


def parts(name: str) -> dict[str, int]:
    c = read(name)
    return count_gpt2(c) if c["model_type"] == "gpt2" else count(c)


def left_over(name: str) -> dict:
    """What the weight file holds beyond the count, and the reason."""
    c, extra = read(name), MODELS[name]["numbers_in_file"] - sum(parts(name).values())
    reasons = {
        0: "nothing",
        c["vocab_size"] * c["hidden_size"]: "the shared token table, stored a second time",
        c["num_hidden_layers"]
        * c["max_position_embeddings"] ** 2: "the causal mask, stored in every block",
    }
    return {"numbers": extra, "reason": reasons.get(extra, "unknown")}


# region: used
def used_per_token(name: str) -> int:
    """Parameters that one token meets: only the experts it is sent to."""
    c, by_part = read(name), parts(name)
    total = sum(by_part.values())
    if "num_experts" not in c:
        return total
    asleep = c["num_experts"] - c["num_experts_per_tok"]
    one = 3 * c["hidden_size"] * c["moe_intermediate_size"]
    return total - c["num_hidden_layers"] * asleep * one


# endregion


def cache_bytes_per_token(name: str) -> int:
    """The KV cache: a key and a value per layer and key head, at 2 bytes per number."""
    c = read(name)
    heads = c["num_attention_heads"]
    head = c.get("head_dim", c["hidden_size"] // heads)
    return 2 * c["num_hidden_layers"] * c.get("num_key_value_heads", heads) * head * 2


def main() -> None:
    for name, model in MODELS.items():
        total, extra = sum(parts(name).values()), left_over(name)
        print(
            f"{model['repo']:28s} counted {total:>14,}   in the file {total + extra['numbers']:>14,}"
        )
        print(f"{'':28s} left over: {extra['reason']}")


if __name__ == "__main__":
    main()
