"""Paths, cached downloads and the small datasets many lessons share.

Nothing here needs the network at import time. Downloads happen only when a
function that needs a file is called, land in ``.cache/`` at the repo root
(override with ``AIO_CACHE_DIR``), and are verified with SHA-256.
"""

from __future__ import annotations

import hashlib
import os
import re
import urllib.request
from pathlib import Path

import numpy as np

from lessons.common.seeds import DEFAULT_SEED, make_rng

LESSON_ID_PATTERN = re.compile(r"^m\d{2}_[a-z0-9_]+/[lc]\d{2}_[a-z0-9_]+$")

TINY_SHAKESPEARE_URL = (
    "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"
)
TINY_SHAKESPEARE_SHA256 = "86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed"


# --------------------------------------------------------------------------- paths


def repo_root() -> Path:
    """The repository root (the folder that holds ``pyproject.toml``)."""
    return Path(__file__).resolve().parents[2]


def validate_lesson_id(lesson_id: str) -> str:
    """Return ``lesson_id`` unchanged, or raise if it is not ``mNN_module/lNN_lesson``."""
    if not LESSON_ID_PATTERN.match(lesson_id):
        raise ValueError(
            f"Invalid lesson id {lesson_id!r}. Expected the form 'm04_transformer/l05_build_a_gpt' "
            "(module folder, slash, lesson folder; see docs/CONVENTIONS.md)."
        )
    return lesson_id


def lesson_id_of(file: str | os.PathLike[str]) -> str:
    """Lesson id of a file inside a lesson folder. Call as ``lesson_id_of(__file__)``."""
    path = Path(file).resolve()
    try:
        parts = path.relative_to(repo_root() / "lessons").parts
    except ValueError:
        raise ValueError(f"{path} is not inside the lessons/ folder") from None
    if len(parts) < 3:
        raise ValueError(f"{path} is not inside a lesson folder (lessons/<module>/<lesson>/...)")
    return validate_lesson_id(f"{parts[0]}/{parts[1]}")


def lesson_dir(lesson_id: str) -> Path:
    """Folder that holds the Python code of a lesson."""
    return repo_root() / "lessons" / validate_lesson_id(lesson_id)


def cache_dir() -> Path:
    """Folder for downloads and other regenerable files. Never committed."""
    path = Path(os.environ.get("AIO_CACHE_DIR", repo_root() / ".cache"))
    path.mkdir(parents=True, exist_ok=True)
    return path


# ----------------------------------------------------------------------- downloads


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url: str, filename: str, *, sha256: str | None = None) -> Path:
    """Download ``url`` once into the cache and return the local path.

    Pass ``sha256`` for anything a lesson's results depend on, so a changed
    upstream file fails loudly instead of silently changing the numbers.
    """
    target = cache_dir() / filename
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(target.suffix + ".part")
        request = urllib.request.Request(url, headers={"User-Agent": "ai-inside-out"})
        with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as out:
            while chunk := response.read(1 << 20):
                out.write(chunk)
        partial.replace(target)
    if sha256 is not None:
        actual = sha256_of(target)
        if actual != sha256:
            target.unlink()
            raise RuntimeError(
                f"Checksum mismatch for {url}: expected {sha256}, got {actual}. "
                "The cached copy was deleted; run again, and if it still fails the upstream file changed."
            )
    return target


def tiny_shakespeare() -> str:
    """The 1.1 MB Tiny Shakespeare corpus (about 1.1 million characters, 65 distinct)."""
    path = fetch(TINY_SHAKESPEARE_URL, "tiny_shakespeare.txt", sha256=TINY_SHAKESPEARE_SHA256)
    return path.read_text(encoding="utf-8")


# ------------------------------------------------------------------ toy 2D datasets

TOY_2D_DATASETS = ("blobs", "moons", "circles", "xor", "spiral")


def toy_2d(
    name: str,
    n: int = 200,
    *,
    noise: float = 0.1,
    seed: int = DEFAULT_SEED,
) -> tuple[np.ndarray, np.ndarray]:
    """Small two-class 2D datasets used across the course, roughly inside [-1, 1]².

    Returns ``(X, y)`` with ``X`` of shape ``(n, 2)`` (float32) and ``y`` of shape
    ``(n,)`` (int64, values 0 and 1). The same ``name``, ``n``, ``noise`` and ``seed``
    always give the same points, and the site uses the same generators, so a
    picture in one lesson matches the numbers in another.
    """
    if name not in TOY_2D_DATASETS:
        raise ValueError(f"Unknown dataset {name!r}. Choose one of {TOY_2D_DATASETS}.")
    rng = make_rng(seed)
    half = n // 2
    y = np.concatenate([np.zeros(half, dtype=np.int64), np.ones(n - half, dtype=np.int64)])

    if name == "blobs":
        centers = np.array([[-0.5, -0.5], [0.5, 0.5]])
        X = centers[y] + rng.normal(scale=0.2 + noise, size=(n, 2))
    elif name == "moons":
        t = rng.uniform(0, np.pi, size=n)
        upper = np.stack([np.cos(t) - 0.5, np.sin(t) - 0.25], axis=1)
        lower = np.stack([0.5 - np.cos(t), 0.25 - np.sin(t)], axis=1)
        X = np.where((y == 0)[:, None], upper, lower) * 0.7
        X = X + rng.normal(scale=noise, size=(n, 2))
    elif name == "circles":
        t = rng.uniform(0, 2 * np.pi, size=n)
        radius = np.where(y == 0, 0.35, 0.85)
        X = np.stack([radius * np.cos(t), radius * np.sin(t)], axis=1)
        X = X + rng.normal(scale=noise, size=(n, 2))
    elif name == "xor":
        X = rng.uniform(-1, 1, size=(n, 2))
        y = ((X[:, 0] > 0) ^ (X[:, 1] > 0)).astype(np.int64)
        X = X + rng.normal(scale=noise * 0.5, size=(n, 2))
    else:  # spiral
        t = np.sqrt(rng.uniform(0, 1, size=n)) * 3 * np.pi
        radius = t / (3 * np.pi)
        angle = t + np.pi * y
        X = np.stack([radius * np.cos(angle), radius * np.sin(angle)], axis=1)
        X = X + rng.normal(scale=noise * 0.3, size=(n, 2))

    order = rng.permutation(n)
    return X[order].astype(np.float32), y[order]
