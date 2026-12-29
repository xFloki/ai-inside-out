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
from collections.abc import Callable, Iterator, Sequence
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
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Þ¿¡])", text) if s.strip()]


# region: chunking
def paragraphs(text: str) -> Iterator[tuple[str, str]]:
    """Every paragraph of a Markdown text with the path of headings above it."""
    path: list[tuple[int, str]] = []  # (level, title) of the open headings, outermost first
    lines: list[str] = []
    in_code = False  # inside a ``` block, a line that starts with # is not a heading
    for line in [*text.splitlines(), ""]:
        if line.lstrip().startswith("```"):
            in_code = not in_code
        heading = None if in_code else re.match(r"(#{1,6})\s+(.*)", line)
        if (heading or not line.strip()) and lines:
            yield " > ".join(title for _, title in path), " ".join(" ".join(lines).split())
            lines = []
        if heading:  # it closes every open heading of the same level or deeper
            level = len(heading.group(1))
            path = [h for h in path if h[0] < level] + [(level, heading.group(2).strip())]
        elif line.strip():
            lines.append(line)


def chunk_document(
    source: str, text: str, max_words: int = MAX_WORDS
) -> list[tuple[str, str, str]]:
    """Cut one Markdown file into (source, heading path, text) pieces of whole sentences."""
    pieces: list[tuple[str, str, str]] = []
    for headings, paragraph in paragraphs(text):
        current: list[str] = []  # the words of the chunk being filled
        for sentence in split_sentences(paragraph):
            words = sentence.split()
            if current and len(current) + len(words) > max_words:
                pieces.append((source, headings, " ".join(current)))
                current = []
            current += words
            while len(current) > max_words:  # one endless "sentence", such as a long list
                pieces.append((source, headings, " ".join(current[:max_words])))
                current = current[max_words:]
        if current:
            pieces.append((source, headings, " ".join(current)))
    return pieces


# endregion


@dataclass
class Index:
    chunks: list[Chunk]
    vectors: np.ndarray  # (n_chunks, dim), unit length
    fingerprint: str  # changes when the text of any chunk changes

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


def fingerprint(chunks: list[Chunk]) -> str:
    digest = hashlib.sha256()
    for chunk in chunks:
        digest.update(f"{chunk.source}\0{chunk.indexed_text}\0".encode())
    return digest.hexdigest()[:16]


# region: ingest
def make_chunks(files: dict[str, str]) -> list[Chunk]:
    pieces = [p for name, text in files.items() for p in chunk_document(name, text, MAX_WORDS)]
    return [Chunk(i, *piece) for i, piece in enumerate(pieces)]


def build_index(files: dict[str, str], embed: Embedder) -> Index:
    chunks = make_chunks(files)
    vectors = embed([c.indexed_text for c in chunks])  # (n_chunks, dim)
    return Index(chunks, vectors, fingerprint(chunks))


def open_index(docs: Path, index_dir: Path, embed: Embedder) -> tuple[Index, bool]:
    """Load the saved index if its chunks are still the right ones; otherwise build and save it.

    Cutting the files is fast and embedding them is slow, so the chunks are made every time and
    compared. Returns the index and whether it was rebuilt.
    """
    files = load_folder(docs)
    if (index_dir / "chunks.json").exists():
        index = Index.load(index_dir)
        if index.fingerprint == fingerprint(make_chunks(files)):
            return index, False
    index = build_index(files, embed)
    index.save(index_dir)
    return index, True


# endregion
