"""The same GPT with no framework: a forward pass in plain NumPy that keeps everything it computes.

``model.py`` is the version you train (PyTorch works out the gradients). This file is
the version you open up. It takes the trained weights as a dictionary of arrays and
returns, next to the logits, every intermediate value: the embeddings, each head's
attention pattern and the residual stream after every sublayer. The model on the
lesson page is a line-by-line TypeScript port of this file
(``web/src/lessons/m04_transformer/_shared/gpt.ts``).

Shape comments: ``T`` positions, ``C = d_model``, ``V = vocab_size``. No batch dimension.
"""

from __future__ import annotations

import json

import numpy as np

from lessons.common.export import export_dir, read_tensors

LESSON = "m04_transformer/l05_build_a_gpt"
Params = dict[str, np.ndarray]


# region: pieces
def linear(x: np.ndarray, weight: np.ndarray, bias: np.ndarray | None = None) -> np.ndarray:
    y = x @ weight.T  # PyTorch stores Linear weights as (out_features, in_features)
    return y if bias is None else y + bias


def layer_norm(x: np.ndarray, weight: np.ndarray, bias: np.ndarray) -> np.ndarray:
    """Give each vector mean 0 and variance 1, then rescale with learned weight and bias."""
    mean = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mean) / np.sqrt(var + 1e-5) * weight + bias


def gelu(x: np.ndarray) -> np.ndarray:
    return 0.5 * x * (1.0 + np.tanh(np.sqrt(2.0 / np.pi) * (x + 0.044715 * x**3)))


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


# endregion


# region: attention
def causal_self_attention(
    x: np.ndarray, p: Params, prefix: str, n_head: int
) -> tuple[np.ndarray, np.ndarray]:
    """Returns what attention adds to the stream (T, C) and its weights (n_head, T, T)."""
    T, C = x.shape
    d_head = C // n_head

    def split_heads(name: str) -> np.ndarray:  # (T, C) -> (n_head, T, d_head)
        y = linear(x, p[f"{prefix}.{name}.weight"], p[f"{prefix}.{name}.bias"])
        return y.reshape(T, n_head, d_head).transpose(1, 0, 2)

    q, k, v = split_heads("query"), split_heads("key"), split_heads("value")
    scores = q @ k.transpose(0, 2, 1) / np.sqrt(d_head)  # (n_head, T, T)
    future = np.triu(np.ones((T, T), dtype=bool), k=1)
    scores = np.where(future, -np.inf, scores)  # a position cannot look ahead
    weights = softmax(scores)  # (n_head, T, T), each row sums to 1
    out = (weights @ v).transpose(1, 0, 2).reshape(T, C)  # glue the heads back together
    return linear(out, p[f"{prefix}.proj.weight"], p[f"{prefix}.proj.bias"]), weights


# endregion


# region: forward
def forward(p: Params, ids: np.ndarray, n_head: int) -> dict:
    """Run the model on one sequence of token ids and keep every intermediate value."""
    T = len(ids)
    n_layer = sum(1 for name in p if name.endswith(".ln1.weight"))
    x = p["wte.weight"][ids] + p["wpe.weight"][:T]  # (T, C): what each token is + where it is
    trace: dict = {"embedding": x, "layers": []}

    for i in range(n_layer):
        h = f"blocks.{i}"
        normed = layer_norm(x, p[f"{h}.ln1.weight"], p[f"{h}.ln1.bias"])
        attn_out, attn_weights = causal_self_attention(normed, p, f"{h}.attn", n_head)
        x = x + attn_out  # attention writes into the residual stream
        after_attn = x

        normed = layer_norm(x, p[f"{h}.ln2.weight"], p[f"{h}.ln2.bias"])
        hidden = gelu(linear(normed, p[f"{h}.mlp.fc.weight"], p[f"{h}.mlp.fc.bias"]))  # (T, 4C)
        x = x + linear(
            hidden, p[f"{h}.mlp.proj.weight"], p[f"{h}.mlp.proj.bias"]
        )  # so does the MLP
        trace["layers"].append(
            {"attention": attn_weights, "after_attn": after_attn, "after_mlp": x}
        )

    trace["logits"] = unembed(p, x)  # (T, V): one score per character, at every position
    return trace


def unembed(p: Params, x: np.ndarray) -> np.ndarray:
    """Final normalisation, then one score per vocabulary entry."""
    return linear(layer_norm(x, p["ln_f.weight"], p["ln_f.bias"]), p["lm_head.weight"])


# endregion


def cross_entropy(logits: np.ndarray, targets: np.ndarray) -> float:
    """Mean of -log p(correct next token) over all positions."""
    probs = softmax(logits.astype(np.float64))
    return float(-np.log(probs[np.arange(len(targets)), targets]).mean())


def early_readout(p: Params, trace: dict) -> np.ndarray:
    """Unembed the residual stream after each sublayer, as if the model stopped there.

    Returns probabilities of shape (1 + 2 * n_layer, T, V): after the embedding, then
    after each attention and each MLP. Interpretability work calls this the logit lens.
    """
    stops = [trace["embedding"]]
    for layer in trace["layers"]:
        stops += [layer["after_attn"], layer["after_mlp"]]
    return np.stack([softmax(unembed(p, x)) for x in stops])


# region: generate
def generate(
    p: Params,
    ids: list[int],
    max_new_tokens: int,
    n_head: int,
    *,
    rng: np.random.Generator | None = None,
    temperature: float = 1.0,
) -> list[int]:
    """Extend ``ids`` one token at a time. Without ``rng`` it always takes the likeliest token."""
    ids = list(ids)
    block_size = p["wpe.weight"].shape[0]
    for _ in range(max_new_tokens):
        logits = forward(p, np.array(ids[-block_size:]), n_head)["logits"][-1]  # (V,)
        if rng is None:
            next_id = int(np.argmax(logits))
        else:
            probs = softmax(logits.astype(np.float64) / temperature)
            next_id = int(rng.choice(len(probs), p=probs))
        ids.append(next_id)
    return ids


# endregion


# ----------------------------------------------------------- weights the site ships


def quantize(array: np.ndarray) -> tuple[np.ndarray, float]:
    """Store a float array as int8 plus one scale: ``array ≈ int8 * scale``."""
    scale = float(np.abs(array).max()) / 127.0 or 1.0
    return np.round(array / scale).astype(np.int8), scale


def dequantize(array: np.ndarray, scale: float) -> np.ndarray:
    return array.astype(np.float32) * np.float32(scale)


def load_exported(name: str = "final") -> tuple[Params, dict]:
    """Load weights exported for the site (``export.py``), exactly as the browser sees them.

    ``name`` is ``"final"`` or a checkpoint name such as ``"step_00250"``. Returns the
    weights and the content of ``model.json`` (config, vocabulary, checkpoints, losses).
    """
    folder = export_dir(LESSON)
    info = json.loads((folder / "model.json").read_text(encoding="utf-8"))["data"]
    if name == "final":
        name = info["checkpoints"][-1]["name"]
    manifest = json.loads((folder / f"{name}.tensors.json").read_text(encoding="utf-8"))
    scales = manifest["meta"]["scales"]
    arrays = read_tensors(LESSON, name)
    return {key: dequantize(arrays[key], scales[key]) for key in arrays}, info


def main() -> None:
    """Write some text with the exported weights: ``python -m ...inference "KING:" 300``."""
    import sys

    from lessons.common.seeds import seed_everything

    prompt = sys.argv[1].replace("\\n", "\n") if len(sys.argv) > 1 else "ROMEO:\n"
    length = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    rng = seed_everything(0)
    params, info = load_exported("final")
    vocab = info["vocab"]
    ids = [vocab.index(ch) for ch in prompt]
    out = generate(params, ids, length, info["config"]["n_head"], rng=rng, temperature=0.8)
    print("".join(vocab[i] for i in out))


if __name__ == "__main__":
    main()
