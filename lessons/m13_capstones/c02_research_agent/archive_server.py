"""MCP server 1: the archive. It can find documents and open them, and nothing else.

    uv run python -m lessons.m13_capstones.c02_research_agent.archive_server [folder] [--plain]

``--plain`` starts the first version: one packed line per hit, and only exact ids accepted.
The page compares the two.
"""

from __future__ import annotations

import sys
from pathlib import Path

from lessons.m13_capstones.c02_research_agent.archive import (
    ARCHIVE,
    Document,
    best_sentence,
    load_archive,
    resolve_id,
    search,
)
from lessons.m13_capstones.c02_research_agent.mcp import Server, Tool, folder_argument


# region: hits
def plain_hit(document: Document, query: str) -> str:
    """First version. Compact, and the model kept passing the whole line back as the id."""
    return f"{document.id} | {document.kind}, {document.date} | {document.title}"


def clear_hit(document: Document, query: str) -> str:
    """Second version: the id stands alone, and one sentence shows why the document matched."""
    return (
        f"id: {document.id}\n"
        f"title: {document.title} ({document.kind}, {document.date})\n"
        f"match: {best_sentence(query, document)}\n"
    )


# endregion


# region: archive_tools
def archive_server(folder: Path = ARCHIVE, plain: bool = False) -> Server:
    documents = load_archive(folder)
    show = plain_hit if plain else clear_hit

    def search_archive(query: str) -> str:
        hits = search(query, documents)
        if not hits:
            return "No document shares a word with this query. Try other words."
        return "\n".join(show(document, query) for document, _ in hits).strip()

    def read_document(id: str) -> str:
        d = documents[resolve_id(id, documents, forgiving=not plain)]
        return f"{d.title} ({d.kind}, {d.date})\n\n{d.text}"

    return Server(
        "archive",
        [
            Tool(
                "search_archive",
                "Find documents by keywords. Returns up to 3 documents, not their full text.",
                {"query": "two to four keywords"},
                search_archive,
            ),
            Tool(
                "read_document",
                "Open one document and read its full text.",
                {"id": "the id of a document that search_archive returned"},
                read_document,
            ),
        ],
    )


# endregion

if __name__ == "__main__":
    archive_server(folder_argument(), plain="--plain" in sys.argv).serve()
