"""Step 1 of the app: turn a folder of documents into a searchable index on disk.

    folder of .md / .txt files  →  chunks  →  vectors  →  index folder (chunks.json, vectors.npy)

Each chunk remembers its file and the headings it sits under, and that heading path is
embedded together with the text: the cheap form of contextual retrieval from the
advanced RAG lesson.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

Embedder = Callable[[Sequence[str]], np.ndarray]
MAX_WORDS = 80


@dataclass(frozen=True)
class Chunk:
    id: int
    source: str  # file name, for example "04_power_system.md"
    headings: str  # heading path, for example "Power system > Fault codes"
    text: str

    @property
    def indexed_text(self) -> str:
        """What is embedded and searched: the heading path, then the text."""
        return f"{self.headings}\n{self.text}" if self.headings else self.text


def load_folder(folder: Path) -> dict[str, str]:
    """Every .md and .txt file directly in ``folder``, as {file name: text}."""
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".md", ".txt"))
    if not files:
        raise FileNotFoundError(f"No .md or .txt files in {folder}")
    return {p.name: p.read_text(encoding="utf-8") for p in files}


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text) if s.strip()]


# region: chunking
def chunk_document(
    source: str, text: str, max_words: int = MAX_WORDS
) -> list[tuple[str, str, str]]:
    """Cut one Markdown file into (source, heading path, text) pieces of whole sentences."""
    pieces: list[tuple[str, str, str]] = []
    path: list[str] = []  # the headings above the current paragraph, outermost first
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        heading = re.match(r"^(#{1,6})\s+(.*)", block)
        if heading:
            level = len(heading.group(1))
            path = [*path[: level - 1], heading.group(2).strip()]
            block = block[heading.end() :].strip()  # text right under the heading, if any
        current: list[str] = []
        for sentence in split_sentences(" ".join(block.split())):
            if current and len(" ".join([*current, sentence]).split()) > max_words:
                pieces.append((source, " > ".join(path), " ".join(current)))
                current = []
            current.append(sentence)
        if current:
            pieces.append((source, " > ".join(path), " ".join(current)))
    return pieces


# endregion


@dataclass
class Index:
    chunks: list[Chunk]
    vectors: np.ndarray  # (n_chunks, dim), unit length
    fingerprint: str  # changes when any file in the folder changes

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        document = {"fingerprint": self.fingerprint, "chunks": [asdict(c) for c in self.chunks]}
        (folder / "chunks.json").write_text(json.dumps(document, ensure_ascii=False), "utf-8")
        np.save(folder / "vectors.npy", self.vectors)

    @staticmethod
    def load(folder: Path) -> Index:
        document = json.loads((folder / "chunks.json").read_text(encoding="utf-8"))
        chunks = [Chunk(**c) for c in document["chunks"]]
        return Index(chunks, np.load(folder / "vectors.npy"), document["fingerprint"])


def fingerprint(files: dict[str, str]) -> str:
    digest = hashlib.sha256()
    for name, text in files.items():
        digest.update(name.encode("utf-8") + b"\0" + text.encode("utf-8") + b"\0")
    return digest.hexdigest()[:16]


# region: ingest
def build_index(files: dict[str, str], embed: Embedder) -> Index:
    chunks: list[Chunk] = []
    for source, text in files.items():
        for piece in chunk_document(source, text):
            chunks.append(Chunk(len(chunks), *piece))
    vectors = embed([c.indexed_text for c in chunks])  # (n_chunks, dim)
    return Index(chunks, vectors, fingerprint(files))


def open_index(docs: Path, index_dir: Path, embed: Embedder) -> tuple[Index, bool]:
    """Load the saved index if the documents have not changed; otherwise build and save it.

    Returns the index and whether it was rebuilt.
    """
    files = load_folder(docs)
    if (index_dir / "chunks.json").exists():
        index = Index.load(index_dir)
        if index.fingerprint == fingerprint(files):
            return index, False
    index = build_index(files, embed)
    index.save(index_dir)
    return index, True


# endregion
