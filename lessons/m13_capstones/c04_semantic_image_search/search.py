"""Search a folder of photos with a sentence, or with another photo.

    uv run python -m lessons.m13_capstones.c04_semantic_image_search.search "trees in fog"
    uv run python -m lessons.m13_capstones.c04_semantic_image_search.search "my dog" --folder ~/Pictures

The first search of a folder embeds every photo once and saves the vectors in ``.cache/``. Later
searches only embed the sentence.
"""

from __future__ import annotations

import argparse
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from lessons.common.data import cache_dir
from lessons.common.export import export_dir
from lessons.m13_capstones.c04_semantic_image_search.encoder import ClipEncoder

LESSON = "m13_capstones/c04_semantic_image_search"
SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}

# Everyday sentences that describe nothing in particular. A photo that scores high for all of
# them scores high for everything, so its average here is subtracted from its searches.
PLAIN_SENTENCES = [
    "a photo",
    "a picture of something",
    "a nice day",
    "something interesting",
    "a place",
    "an object",
    "my favorite picture",
    "a photo I took last year",
]


# region: index
@dataclass
class Index:
    """The whole database: one row of 512 numbers per photo."""

    names: list[str]
    vectors: np.ndarray  # (photos, 512), every row one unit long
    usual: np.ndarray  # (photos,) the score each photo gets for sentences about nothing

    def search(self, query: np.ndarray, top: int = 5, *, corrected: bool = True):
        """The ``top`` best photos for one query vector, with their scores."""
        scores = self.vectors @ query  # cosine similarity, because all rows are unit vectors
        if corrected:
            scores = scores - self.usual
        order = np.argsort(-scores)[:top]
        return [(self.names[i], float(scores[i])) for i in order]


def build_index(folder: Path, encoder: ClipEncoder) -> Index:
    paths = sorted(p for p in folder.rglob("*") if p.suffix.lower() in SUFFIXES)
    if not paths:
        raise SystemExit(f"No photos in {folder}")
    vectors = encoder.photos(paths)
    usual = (vectors @ encoder.texts(PLAIN_SENTENCES).T).mean(axis=1)
    return Index([str(p.relative_to(folder)) for p in paths], vectors, usual)


# endregion


def load_or_build(folder: Path, encoder: ClipEncoder) -> Index:
    """Reuse the saved vectors while the folder holds the same files."""
    folder = folder.expanduser().resolve()
    files = sorted(p for p in folder.rglob("*") if p.suffix.lower() in SUFFIXES)
    listing = "\n".join(f"{p} {p.stat().st_size} {p.stat().st_mtime_ns}" for p in files)
    key = hashlib.sha256(listing.encode()).hexdigest()[:16]
    saved = cache_dir() / LESSON / f"index_{key}.npz"
    if saved.exists():
        data = np.load(saved)
        return Index(list(data["names"]), data["vectors"], data["usual"])
    index = build_index(folder, encoder)
    saved.parent.mkdir(parents=True, exist_ok=True)
    np.savez(saved, names=index.names, vectors=index.vectors, usual=index.usual)
    return index


# region: names
def search_names(names: list[str], query: str) -> list[int]:
    """The search a file browser offers: how many words of the query are in the file name?"""
    words = re.findall(r"[a-z]+", query.lower())
    hits = [sum(word in re.findall(r"[a-z]+", name.lower()) for word in words) for name in names]
    return [i for i in np.argsort(-np.array(hits), kind="stable") if hits[i] > 0]


# endregion


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("query", help="a sentence, or the path of a photo")
    parser.add_argument("--folder", type=Path, default=export_dir(LESSON) / "photos")
    parser.add_argument("--top", type=int, default=5)
    args = parser.parse_args()

    encoder = ClipEncoder()
    index = load_or_build(args.folder, encoder)
    is_photo = Path(args.query).suffix.lower() in SUFFIXES
    if is_photo:
        query = encoder.photos([Path(args.query)])[0]
    else:
        query = encoder.texts([args.query])[0]
    # The correction is measured with sentences, so it only fits a search with a sentence.
    for name, score in index.search(query, args.top, corrected=not is_photo):
        print(f"{score:6.3f}  {name}")


if __name__ == "__main__":
    main()
