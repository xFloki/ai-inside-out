"""The archive: fifteen short documents about a made-up video game, and a keyword search.

Moth Lantern Games and its game *Lanternfall* do not exist, so no language model can answer
from memory. Any folder of ``.md`` files works; the header lines (title, date, kind) are optional.
"""

from __future__ import annotations

import difflib
import math
import re
from dataclasses import dataclass
from pathlib import Path

ARCHIVE = Path(__file__).parent / "archive"
STOP_WORDS = """
a an and are as at be by did do does for from game had has have how in is it its
much of on or that the their this to was were what when where which who why with
lanternfall
"""
STOP = set(STOP_WORDS.split())


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    date: str
    kind: str
    text: str


def load_archive(folder: Path = ARCHIVE) -> dict[str, Document]:
    documents = {}
    for path in sorted(folder.glob("*.md")):
        text = path.read_text(encoding="utf-8").strip()
        fields = {"title": path.stem, "date": "no date", "kind": "document"}
        if text.startswith("title: "):
            header, _, text = text.partition("\n\n")
            fields |= dict(line.split(": ", 1) for line in header.splitlines())
        documents[path.stem] = Document(path.stem, **fields, text=text.strip())
    if not documents:
        raise FileNotFoundError(f"No .md documents in {folder}")
    return documents


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[^\W_]+(?:\.\d+)*", text.lower()) if w not in STOP]


# region: search
def search(query: str, documents: dict[str, Document], n: int = 3) -> list[tuple[Document, float]]:
    """Rank documents by shared words. A word that few documents contain counts more."""
    texts = {d.id: words(f"{d.title} {d.text}") for d in documents.values()}
    scored = []
    for document in documents.values():
        score = 0.0
        for word in set(words(query)):
            containing = sum(word in text for text in texts.values())
            if word in texts[document.id]:
                score += math.log(1 + len(documents) / containing)
        if score > 0:
            scored.append((document, score))
    return sorted(scored, key=lambda pair: (-pair[1], pair[0].id))[:n]


# endregion


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def best_sentence(query: str, document: Document) -> str:
    """The sentence that shares most words with the query; the first one when none does."""
    wanted = set(words(query))
    return max(sentences(document.text), key=lambda s: len(wanted & set(words(s))))


# region: resolve_id
def resolve_id(given: str, documents: dict[str, Document], forgiving: bool = True) -> str:
    """The document that ``given`` means. A forgiving tool also reads 'id: goose' as 'goose'."""
    if given in documents:
        return given
    named = [id for id in documents if re.search(rf"(?<![\w.-]){re.escape(id)}(?![\w-])", given)]
    if forgiving and len(named) == 1:
        return named[0]
    message = f"There is no document '{given}'. Use an id from search_archive."
    if forgiving and (close := difflib.get_close_matches(given, documents, n=1)):
        message += f" Did you mean '{close[0]}'?"
    raise ValueError(message)


# endregion


def normalize(text: str) -> str:
    """Ignore what does not change the words: capitals, spacing and quotation marks."""
    text = text.lower().replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text).strip(" \"'.")
