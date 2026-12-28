"""Write the data the site shows.

Every interactive piece reads files from ``web/public/data/<lessonId>/``. Those
files are produced only by a lesson's ``export.py`` through the functions here,
so they are reproducible, small, and carry a note of where they came from.

    from lessons.common.export import write_json, write_tensors

    LESSON = "m04_transformer/l05_build_a_gpt"
    write_json(LESSON, "loss_curve", {"steps": steps, "loss": loss}, seed=0)
    write_tensors(LESSON, "weights", {"wte": wte, "wpe": wpe}, seed=0)

Formats (the site's ``loadData()`` / ``loadTensors()`` helpers read exactly these):

* ``<name>.json``: ``{"meta": {...}, "data": <your payload>}``.
* ``<name>.bin`` + ``<name>.tensors.json``: raw little-endian arrays, back to back, each
  starting on a 4-byte boundary, and a manifest with dtype, shape and byte offset per array.

Budgets, enforced here and by the lesson doctor: 5 MB per file, 15 MB per lesson.
"""

from __future__ import annotations

import json
import math
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np

from lessons.common.data import repo_root, validate_lesson_id

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_LESSON_BYTES = 15 * 1024 * 1024
TENSOR_FORMAT = "aio-tensors/1"
JSON_FORMAT = "aio-data/1"
TENSOR_DTYPES = ("float32", "int8", "uint8", "int16", "int32")


class ExportBudgetError(RuntimeError):
    """A data file or a lesson's data folder is larger than the budget allows."""


def data_root() -> Path:
    """``web/public/data`` (override with ``AIO_DATA_DIR``, which the tests do)."""
    return Path(os.environ.get("AIO_DATA_DIR", repo_root() / "web" / "public" / "data"))


def export_dir(lesson_id: str) -> Path:
    """Folder the site reads this lesson's data from. Created on demand."""
    path = data_root() / validate_lesson_id(lesson_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _generator_name() -> str:
    """Best guess of the module that is exporting, for the ``meta.generator`` field."""
    main = sys.modules.get("__main__")
    spec = getattr(main, "__spec__", None)
    if spec is not None and spec.name:
        return spec.name
    file = getattr(main, "__file__", None)
    if file:
        try:
            relative = Path(file).resolve().relative_to(repo_root())
            return ".".join(relative.with_suffix("").parts)
        except ValueError:
            pass
    return "unknown"


def _meta(lesson_id: str, fmt: str, seed: int | None, extra: Mapping[str, Any] | None) -> dict:
    meta: dict[str, Any] = {"format": fmt, "lesson": lesson_id, "generator": _generator_name()}
    if seed is not None:
        meta["seed"] = seed
    if extra:
        meta.update(to_jsonable(extra))
    return meta


def to_jsonable(obj: Any, *, digits: int | None = None) -> Any:
    """Convert NumPy / PyTorch values into plain JSON types.

    ``digits`` rounds every float to that many significant digits, which keeps
    files small and stable across platforms. NaN and infinities become ``None``
    because JSON has no way to write them.
    """
    if obj is None or isinstance(obj, (bool, str, int)):
        return obj
    if isinstance(obj, float):
        if not math.isfinite(obj):
            return None
        if digits is None or obj == 0.0:
            return obj
        return float(f"{obj:.{digits}g}")
    if isinstance(obj, np.generic):
        return to_jsonable(obj.item(), digits=digits)
    if isinstance(obj, np.ndarray):
        return to_jsonable(obj.tolist(), digits=digits)
    if hasattr(obj, "detach") and hasattr(obj, "numpy"):  # torch.Tensor, without importing torch
        return to_jsonable(obj.detach().cpu().numpy(), digits=digits)
    if isinstance(obj, Mapping):
        return {str(key): to_jsonable(value, digits=digits) for key, value in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        items = sorted(obj) if isinstance(obj, (set, frozenset)) else obj
        return [to_jsonable(value, digits=digits) for value in items]
    if isinstance(obj, Path):
        return obj.as_posix()
    if hasattr(obj, "__dataclass_fields__"):
        return {
            name: to_jsonable(getattr(obj, name), digits=digits)
            for name in obj.__dataclass_fields__
        }
    raise TypeError(f"Cannot export a value of type {type(obj).__name__} to JSON: {obj!r}")


def _check_name(name: str) -> None:
    if not name or any(ch in name for ch in "/\\ ") or name.startswith(".") or "." in name:
        raise ValueError(
            f"Invalid data name {name!r}: use a plain name such as 'loss_curve' (no folders, no extension)."
        )


def _write_bytes(path: Path, payload: bytes) -> None:
    if len(payload) > MAX_FILE_BYTES:
        raise ExportBudgetError(
            f"{path.name} would be {len(payload) / 1e6:.1f} MB; the budget is "
            f"{MAX_FILE_BYTES / 1e6:.0f} MB per file. Export less (fewer steps, fewer digits, "
            "a smaller model, int8 weights) or split it into files that load on demand."
        )
    path.write_bytes(payload)


def check_budget(lesson_id: str) -> int:
    """Raise ``ExportBudgetError`` if the lesson's data exceeds a budget. Returns total bytes."""
    total = 0
    for file in sorted(export_dir(lesson_id).rglob("*")):
        if not file.is_file():
            continue
        size = file.stat().st_size
        if size > MAX_FILE_BYTES:
            raise ExportBudgetError(f"{file.name} is {size / 1e6:.1f} MB (limit 5 MB per file).")
        total += size
    if total > MAX_LESSON_BYTES:
        raise ExportBudgetError(
            f"Data for {lesson_id} totals {total / 1e6:.1f} MB (limit 15 MB per lesson). "
            "Delete files the page no longer loads, or export less."
        )
    return total


def write_json(
    lesson_id: str,
    name: str,
    data: Any,
    *,
    seed: int | None = None,
    digits: int | None = 5,
    meta: Mapping[str, Any] | None = None,
) -> Path:
    """Write ``web/public/data/<lessonId>/<name>.json`` and return its path.

    Floats are rounded to ``digits`` significant digits (pass ``None`` to keep
    full precision). The output is byte-for-byte the same on every run with the
    same inputs: no timestamps, stable key order as given.
    """
    _check_name(name)
    document = {
        "meta": _meta(lesson_id, JSON_FORMAT, seed, meta),
        "data": to_jsonable(data, digits=digits),
    }
    payload = json.dumps(document, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    path = export_dir(lesson_id) / f"{name}.json"
    _write_bytes(path, (payload + "\n").encode("utf-8"))
    check_budget(lesson_id)
    return path


def write_tensors(
    lesson_id: str,
    name: str,
    tensors: Mapping[str, Any],
    *,
    dtype: str = "float32",
    seed: int | None = None,
    meta: Mapping[str, Any] | None = None,
) -> Path:
    """Write arrays to ``<name>.bin`` with a ``<name>.tensors.json`` manifest; return the manifest path.

    Every array is converted to ``dtype`` (``float32`` unless stated). To ship
    quantised weights, quantise them yourself, pass the integer arrays with
    ``dtype="int8"``, and record the scales under ``meta``.
    """
    _check_name(name)
    if dtype not in TENSOR_DTYPES:
        raise ValueError(f"dtype must be one of {TENSOR_DTYPES}, got {dtype!r}")
    little_endian = np.dtype(dtype).newbyteorder("<")

    chunks: list[bytes] = []
    entries: dict[str, dict[str, Any]] = {}
    offset = 0
    for key, value in tensors.items():
        if hasattr(value, "detach"):
            value = value.detach().cpu().numpy()
        array = np.asarray(value).astype(little_endian)  # tobytes() below always writes C order
        raw = array.tobytes()
        entries[str(key)] = {
            "dtype": dtype,
            "shape": list(array.shape),
            "offset": offset,
            "byteLength": len(raw),
        }
        padding = (-len(raw)) % 4
        chunks.append(raw + b"\0" * padding)
        offset += len(raw) + padding

    blob = b"".join(chunks)
    folder = export_dir(lesson_id)
    _write_bytes(folder / f"{name}.bin", blob)
    manifest = {
        "meta": _meta(lesson_id, TENSOR_FORMAT, seed, meta),
        "file": f"{name}.bin",
        "byteLength": len(blob),
        "littleEndian": True,
        "tensors": entries,
    }
    manifest_path = folder / f"{name}.tensors.json"
    payload = json.dumps(manifest, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    _write_bytes(manifest_path, (payload + "\n").encode("utf-8"))
    check_budget(lesson_id)
    return manifest_path


def read_json(lesson_id: str, name: str) -> Any:
    """Read back the ``data`` part of a file written by :func:`write_json` (handy in tests)."""
    return json.loads((export_dir(lesson_id) / f"{name}.json").read_text(encoding="utf-8"))["data"]


def read_tensors(lesson_id: str, name: str) -> dict[str, np.ndarray]:
    """Read back the arrays written by :func:`write_tensors` (handy in tests)."""
    folder = export_dir(lesson_id)
    manifest = json.loads((folder / f"{name}.tensors.json").read_text(encoding="utf-8"))
    blob = (folder / manifest["file"]).read_bytes()
    arrays = {}
    for key, entry in manifest["tensors"].items():
        dtype = np.dtype(entry["dtype"]).newbyteorder("<")
        count = int(np.prod(entry["shape"])) if entry["shape"] else 1
        array = np.frombuffer(blob, dtype=dtype, count=count, offset=entry["offset"])
        arrays[key] = array.reshape(entry["shape"])
    return arrays
