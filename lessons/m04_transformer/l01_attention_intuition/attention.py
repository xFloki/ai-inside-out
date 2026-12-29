"""Attention in a few lines of NumPy.

Attention is a soft dictionary lookup. A normal dictionary returns the one
value whose key matches your query exactly. Attention scores every key against
the query, turns the scores into weights that sum to 1, and returns the
weighted blend of all the values.

Run it:

    uv run python -m lessons.m04_transformer.l01_attention_intuition.attention
"""

from __future__ import annotations

import numpy as np


# region: softmax
def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """Turn any row of numbers into positive weights that sum to 1."""
    x = x - x.max(axis=axis, keepdims=True)  # same result, but exp() cannot overflow
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)


# endregion


# region: hard_lookup
def hard_lookup(query: np.ndarray, keys: np.ndarray, values: np.ndarray) -> np.ndarray:
    """A forgiving dictionary: return the value whose key matches the query best."""
    scores = keys @ query  # (n_keys,)
    return values[np.argmax(scores)]  # winner takes all


# endregion


# region: attention
def attention(
    queries: np.ndarray, keys: np.ndarray, values: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Every query collects a blend of the values, weighted by how well each key matches it.

    queries (n_queries, d_k)   what each token is looking for
    keys    (n_keys, d_k)      what each token can be found by
    values  (n_keys, d_v)      what each token hands over when it is picked
    """
    d_k = keys.shape[-1]
    scores = queries @ keys.T / np.sqrt(d_k)  # (n_queries, n_keys) one score per pair
    weights = softmax(scores, axis=-1)  # (n_queries, n_keys) every row sums to 1
    output = weights @ values  # (n_queries, d_v) the blend each query takes home
    return output, weights


# endregion


# region: toy
# A hand-made example, small enough to check with a calculator. The two key
# dimensions are invented for the lesson: "is a thing" and "is alive".
TOY_TOKENS = ["animal", "street", "cross", "because"]
TOY_KEYS = np.array(
    [
        [2.0, 2.0],  # animal: a thing, alive
        [2.0, -2.0],  # street: a thing, not alive
        [-2.0, 0.0],  # cross: not a thing
        [-2.0, -2.0],  # because: not a thing, not alive
    ]
)
TOY_VALUES = np.array(
    [
        [1.0, 0.0, 0.0],  # animal hands over "animal-ness"
        [0.0, 1.0, 0.0],  # street hands over "street-ness"
        [0.0, 0.0, 1.0],  # the other two hand over "something else"
        [0.0, 0.0, 1.0],
    ]
)
TOY_QUERY_TOKEN = "it"
TOY_QUERY = np.array([[1.0, 1.0]])  # "it" asks: which earlier token is a living thing?
# endregion

# Other questions the same token could ask, to try on the page.
TOY_QUERIES = {
    "a living thing": [1.0, 1.0],
    "a thing that is not alive": [1.0, -1.0],
    "not a thing at all": [-1.0, 0.0],
}


def toy_example() -> dict:
    """Run attention on the hand-made example and return every intermediate number."""
    d_k = TOY_KEYS.shape[-1]
    raw_scores = TOY_QUERY @ TOY_KEYS.T  # (1, 4)
    output, weights = attention(TOY_QUERY, TOY_KEYS, TOY_VALUES)
    return {
        "tokens": TOY_TOKENS,
        "query_token": TOY_QUERY_TOKEN,
        "key_dims": ["thing", "alive"],
        "value_dims": ["animal-ness", "street-ness", "something else"],
        "query": TOY_QUERY[0],
        "keys": TOY_KEYS,
        "values": TOY_VALUES,
        "dot_products": raw_scores[0],
        "scores": raw_scores[0] / np.sqrt(d_k),
        "weights": weights[0],
        "output": output[0],
        "hard_output": hard_lookup(TOY_QUERY[0], TOY_KEYS, TOY_VALUES),
        "queries": [
            {
                "label": label,
                "query": query,
                "weights": attention(np.array([query]), TOY_KEYS, TOY_VALUES)[1][0],
            }
            for label, query in TOY_QUERIES.items()
        ],
    }


def main() -> None:
    toy = toy_example()
    np.set_printoptions(precision=3, suppress=True)
    print(f'query from "{toy["query_token"]}": {toy["query"]}')
    print(f"{'token':>8}  {'key':>10}  {'q·k':>5}  {'score':>6}  {'weight':>6}")
    for i, token in enumerate(toy["tokens"]):
        print(
            f"{token:>8}  {toy['keys'][i]!s:>10}  {toy['dot_products'][i]:5.1f}"
            f"  {toy['scores'][i]:6.2f}  {toy['weights'][i]:6.3f}"
        )
    print("soft lookup (attention):", toy["output"])
    print("hard lookup (best match):", toy["hard_output"])


if __name__ == "__main__":
    main()
