"""The Python of this course, one idiom at a time, for someone who reads Java.

Every array expression below has a twin in ``Idioms.java``, written as plain loops. Run both:

    uv run python -m lessons.m00_start_here.l03_python_for_java.idioms
    java lessons/m00_start_here/l03_python_for_java/Idioms.java
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

# region: arrays
x = np.arange(12).reshape(3, 4)  # 0 to 11 in 3 rows of 4
b = np.array([10, 20, 30, 40])  # shape (4,)
c = np.array([100, 200, 300])  # shape (3,)
m = np.array([[1, 2], [3, 4]])
k = np.array([[10, 20], [30, 40]])
# endregion

ARRAYS = {"x": x, "b": b, "c": c, "m": m, "k": k}


@dataclass(frozen=True)
class Idiom:
    """One expression, the arrays it reads and the function that runs it."""

    name: str  # also the name of its region in Idioms.java
    code: str
    inputs: tuple[str, ...]
    run: Callable[..., np.ndarray]
    how: str = "pick"  # what one result entry is made of: pick, sum, add, times or matmul
    column: str = ""  # the input that the expression turns into a column with [:, None]


ONE_ARRAY = [
    Idiom("row", "x[1]", ("x",), lambda x: x[1]),
    Idiom("column", "x[:, 1]", ("x",), lambda x: x[:, 1]),
    Idiom("last_two", "x[:, -2:]", ("x",), lambda x: x[:, -2:]),
    Idiom("corner", "x[1:, :2]", ("x",), lambda x: x[1:, :2]),
    Idiom("condition", "x[x > 5]", ("x",), lambda x: x[x > 5]),
    Idiom("sum_axis0", "x.sum(axis=0)", ("x",), lambda x: x.sum(axis=0), "sum"),
    Idiom("sum_axis1", "x.sum(axis=1)", ("x",), lambda x: x.sum(axis=1), "sum"),
    Idiom(
        "sum_keepdims",
        "x.sum(axis=1, keepdims=True)",
        ("x",),
        lambda x: x.sum(axis=1, keepdims=True),
        "sum",
    ),
    Idiom("cumsum", "x.cumsum(axis=1)", ("x",), lambda x: x.cumsum(axis=1), "sum"),
    Idiom("transpose", "x.T", ("x",), lambda x: x.T),
    Idiom("reshape", "x.reshape(4, 3)", ("x",), lambda x: x.reshape(4, 3)),
]

TWO_ARRAYS = [
    Idiom("add_row", "x + b", ("x", "b"), lambda x, b: x + b, "add"),
    Idiom("add_mismatch", "x + c", ("x", "c"), lambda x, c: x + c, "add"),
    Idiom("add_column", "x + c[:, None]", ("x", "c"), lambda x, c: x + c[:, None], "add", "c"),
    Idiom("add_table", "c[:, None] + b", ("c", "b"), lambda c, b: c[:, None] + b, "add", "c"),
    Idiom("times", "m * k", ("m", "k"), lambda m, k: m * k, "times"),
    Idiom("matmul", "m @ k", ("m", "k"), lambda m, k: m @ k, "matmul"),
]


def sources(idiom: Idiom) -> list[list[list[int]]]:
    """For each entry of the result, the entries of each input that it depends on.

    Found by experiment: nudge one input entry and see which results move. The nudge is small and
    downward, so that no entry crosses the 5 in ``x > 5``.
    """
    arrays = [ARRAYS[name].astype(float) for name in idiom.inputs]
    before = idiom.run(*arrays).ravel()
    found: list[list[list[int]]] = [[[] for _ in arrays] for _ in before]
    for which, array in enumerate(arrays):
        for position in range(array.size):
            nudged = [a.copy() for a in arrays]
            nudged[which].flat[position] -= 0.25
            for entry in np.flatnonzero(idiom.run(*nudged).ravel() != before):
                found[entry][which].append(position)
    return found


# region: softmax
def softmax(x):
    e = np.exp(x)
    return e / e.sum(axis=-1, keepdims=True)


# endregion


# region: everyday
words = ["red", "apple", "fig"]

lengths = [len(w) for w in words]

small = [w for w in words if len(w) < 4]

sizes = {w: len(w) for w in words}

longest = max(words, key=lambda w: len(w))
# endregion


# region: calls
def generate(prompt, *, temperature=1.0, n=3):
    text = prompt + "!" * n
    return text, temperature


text, _ = generate("Go", n=2)
# endregion


# region: small
def small_differences() -> dict[str, object]:
    return {"7 / 2": 7 / 2, "7 // 2": 7 // 2, "-1 % 5": -1 % 5, "words[-1]": words[-1]}


# endregion


# region: view
def slice_is_a_view() -> tuple[int, int]:
    x = np.arange(12).reshape(3, 4)
    part = x[:, 1]
    part[0] = 99  # x[0, 1] is now 99 too
    picked = x[x > 5]
    picked[0] = -1  # x does not change, but x[x > 5] = 0 would change it
    return int(x[0, 1]), int(x.min())


# endregion


# region: silent
def silent_broadcast() -> tuple[float, tuple[int, ...]]:
    y = np.array([1.0, 2.0, 3.0])  # shape (3,)
    guess = np.array([[1.0], [2.0], [3.0]])  # shape (3, 1)
    error = guess - y  # shape (3, 3)
    return float((error**2).mean()), error.shape


# endregion


def main() -> None:
    for idiom in ONE_ARRAY + TWO_ARRAYS:
        try:
            out = idiom.run(*(ARRAYS[name] for name in idiom.inputs))
            print(f"{idiom.code:30} {out.shape!s:8} {out.tolist()}")
        except ValueError as error:
            print(f"{idiom.code:30} ValueError: {error}")
    print("after writing to a slice:", slice_is_a_view())
    loss, shape = silent_broadcast()
    print(f"perfect guess, wrong shape: loss {loss:.2f}, error shape {shape}")


if __name__ == "__main__":
    main()
