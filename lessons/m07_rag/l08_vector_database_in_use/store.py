"""Keep an index in step with documents that change.

Every row of the store carries its vector and also where it came from. That is what makes it
possible to find the rows of a page again when somebody edits the page. Three ways to do it:

    add        cut and embed the new version, and insert it. The old rows stay.
    position   name each row "page#3" and overwrite. Rows past the new end stay.
    content    name each row by its text. Embed only new texts, delete those that are gone.

    uv run python -m lessons.m07_rag.l08_vector_database_in_use.store     # needs MiniLM, 90 MB once
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from lessons.m07_rag.l08_vector_database_in_use.embedder import embed

HANDBOOK = (
    Path(__file__).parents[3] / "web/public/data/m07_rag/l01_rag_from_scratch/corpus.json"
)  # the 24 pages that lesson 1 exports; lessons never import each other
PAGE = "06_kitchen_and_meals"
QUESTION = "At what time is dinner?"
Embed = Callable[[Sequence[str]], np.ndarray]


def load_pages() -> dict[str, str]:
    documents = json.loads(HANDBOOK.read_text(encoding="utf-8"))["data"]["documents"]
    return {document["id"]: document["text"] for document in documents}


# region: store
@dataclass
class Row:
    page: str  # where the text came from: the reason you can find it again
    text: str
    vector: np.ndarray


@dataclass
class Store:
    embed: Embed
    rows: dict[str, Row] = field(default_factory=dict)  # id -> row
    n_embedded: int = 0

    def upsert(self, ids: Sequence[str], page: str, texts: Sequence[str]) -> None:
        """Insert the rows, or replace those whose id exists."""
        if texts:
            for name, text, vector in zip(ids, texts, self.embed(texts)):
                self.rows[name] = Row(page, text, vector)
        self.n_embedded += len(texts)

    def delete(self, ids: Sequence[str]) -> None:
        for name in ids:
            del self.rows[name]

    def ids_of(self, page: str) -> list[str]:
        return [name for name, row in self.rows.items() if row.page == page]

    def search(self, question: str, k: int) -> list[str]:
        names = list(self.rows)
        vectors = np.stack([row.vector for row in self.rows.values()])  # (n, dim)
        scores = vectors @ self.embed([question])[0]
        return [names[i] for i in np.argsort(-scores, kind="stable")[:k]]


# endregion


# region: sync
def sync_add(store: Store, page: str, chunks: Sequence[str]) -> None:
    """Every version gets new ids, so nothing is ever replaced."""
    start = len(store.rows)
    store.upsert([f"{start + i}" for i in range(len(chunks))], page, chunks)


def sync_position(store: Store, page: str, chunks: Sequence[str]) -> None:
    """The id is the place in the page. Skip a place whose text is the same."""
    ids = [f"{page}#{i}" for i in range(len(chunks))]
    old = {name: store.rows[name].text for name in store.ids_of(page)}
    changed = [(name, text) for name, text in zip(ids, chunks) if old.get(name) != text]
    store.upsert([name for name, _ in changed], page, [text for _, text in changed])


def sync_content(store: Store, page: str, chunks: Sequence[str]) -> None:
    """The id is a hash of the text: same text, same id, nothing to do."""
    wanted = {content_id(page, text): text for text in chunks}
    stored = set(store.ids_of(page))
    new = [name for name in wanted if name not in stored]
    store.upsert(new, page, [wanted[name] for name in new])
    store.delete([name for name in stored if name not in wanted])


def content_id(page: str, text: str) -> str:
    return hashlib.sha256(f"{page}\n{text}".encode()).hexdigest()[:16]


# endregion

SYNCS = {"add": sync_add, "position": sync_position, "content": sync_content}


def by_paragraph(text: str) -> list[str]:
    """One chunk per paragraph, with the heading above it."""
    chunks, heading = [], ""
    for block in text.strip().split("\n\n"):
        if block.startswith("#"):
            heading = block.lstrip("# ")
        else:
            chunks.append(f"{heading}. {block}")
    return chunks


def by_words(text: str, size: int = 60) -> list[str]:
    """Windows of ``size`` words, end to end."""
    words = text.replace("#", "").split()
    return [" ".join(words[i : i + size]) for i in range(0, len(words), size)]


CHUNKERS = {"paragraph": by_paragraph, "words": by_words}


def edits(text: str) -> dict[str, str]:
    """Four things people do to a page."""
    head, body = text.split("\n\n", 1)
    note = "The kitchen has a new oven. Ask the cook to show you how it works before you use it."
    return {
        "number": text.replace("dinner is at 19:00", "dinner is at 19:30"),
        "insert": f"{head}\n\n{note}\n\n{body}",
        "cut": text[: text.index("## House rules")].rstrip(),
        "delete": "",
    }


def build(chunker: Callable[[str], list[str]], sync: Callable, embed: Embed) -> Store:
    store = Store(embed)
    for page, text in load_pages().items():
        sync(store, page, chunker(text))
    store.n_embedded = 0
    return store


def run(chunker_id: str, edit_id: str, sync_id: str, embed: Embed = embed) -> dict:
    """Edit one page, sync the store, and describe the rows of that page and what is found."""
    chunker, sync = CHUNKERS[chunker_id], SYNCS[sync_id]
    old = load_pages()[PAGE]
    new = edits(old)[edit_id]
    store = build(chunker, sync, embed)
    before = {name: store.rows[name].text for name in store.ids_of(PAGE)}
    chunks = chunker(new) if new else []
    sync(store, PAGE, chunks)
    rows = []
    for name in store.ids_of(PAGE):
        text = store.rows[name].text
        state = "stale" if text not in chunks else "kept" if before.get(name) == text else "new"
        rows.append({"id": name, "text": text, "state": state})
    if sync_id == "add":  # a second copy of a text that has not changed
        fresh = {row["text"] for row in rows if row["id"] not in before}
        for row in rows:
            if row["id"] in before and row["text"] in fresh:
                row["state"] = "copy"
    found = store.search(QUESTION, 3)
    return {
        "chunker": chunker_id,
        "edit": edit_id,
        "sync": sync_id,
        "embedded": store.n_embedded,
        "chunks_now": len(chunks),
        "rows": rows,
        "found": [{"id": name, "page": store.rows[name].page} for name in found],
    }


def run_all(embed: Embed = embed) -> list[dict]:
    return [
        run(chunker, edit, sync, embed)
        for chunker in CHUNKERS
        for edit in ("number", "insert", "cut", "delete")
        for sync in SYNCS
    ]


def main() -> None:
    print("Edit one page of the handbook, then sync. Rows of that page in the store:\n")
    print(
        f"{'chunks by':<11}{'edit':<8}{'sync':<10}{'embedded':>9}{'right':>7}{'old':>5}{'twice':>7}"
    )
    for result in run_all():
        states = [row["state"] for row in result["rows"]]
        right = states.count("kept") + states.count("new")
        print(
            f"{result['chunker']:<11}{result['edit']:<8}{result['sync']:<10}"
            f"{result['embedded']:>9}{right:>7}{states.count('stale'):>5}{states.count('copy'):>7}"
        )


if __name__ == "__main__":
    main()
