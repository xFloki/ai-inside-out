"""Export the data that the "Python for Java readers" page shows.

    uv run python -m lessons.m00_start_here.l03_python_for_java.export

For every expression in idioms.py: the arrays it reads, the result NumPy gives, which input
entries each result entry comes from, and the Java loops, read from Idioms.java.
Writes to web/public/data/m00_start_here/l03_python_for_java/. Running it twice gives identical files.
"""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import numpy as np

from lessons.common.export import write_json
from lessons.m00_start_here.l03_python_for_java.idioms import (
    ARRAYS,
    ONE_ARRAY,
    TWO_ARRAYS,
    Idiom,
    sources,
)

LESSON = "m00_start_here/l03_python_for_java"
JAVA_FILE = Path(__file__).with_name("Idioms.java")


def java_region(name: str) -> str:
    """The lines between ``// region: name`` and ``// endregion`` in Idioms.java."""
    source = JAVA_FILE.read_text(encoding="utf-8")
    found = re.search(rf"// region: {name}\n(.*?)\n *// endregion", source, re.DOTALL)
    if found is None:
        raise KeyError(f"Idioms.java has no region {name!r}")
    return textwrap.dedent(found.group(1))


def as_array(array: np.ndarray) -> dict:
    return {"shape": list(array.shape), "values": array.ravel().tolist()}


def as_input(idiom: Idiom, name: str) -> dict:
    """An input as the expression uses it: c[:, None] is drawn as a column."""
    array = ARRAYS[name]
    if name == idiom.column:
        return {"name": name, "label": f"{name}[:, None]", **as_array(array[:, None])}
    return {"name": name, "label": name, **as_array(array)}


def describe(idiom: Idiom) -> dict:
    arrays = [ARRAYS[name] for name in idiom.inputs]
    entry = {
        "name": idiom.name,
        "code": idiom.code,
        "how": idiom.how,
        "inputs": [as_input(idiom, name) for name in idiom.inputs],
        "java": java_region(idiom.name),
    }
    try:
        result = idiom.run(*arrays)
    except ValueError as error:
        return entry | {"error": str(error).strip()}
    return entry | {"output": as_array(result), "sources": sources(idiom)}


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    return {"one": [describe(i) for i in ONE_ARRAY], "two": [describe(i) for i in TWO_ARRAYS]}


def main() -> None:
    path = write_json(LESSON, "idioms", build())
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
