"""MCP server 2: the notebook. It only accepts a note if its quote is really in the document.

uv run python -m lessons.m13_capstones.c02_research_agent.notebook_server [folder]
"""

from __future__ import annotations

import sys
from pathlib import Path

from lessons.m13_capstones.c02_research_agent.archive import (
    ARCHIVE,
    load_archive,
    normalize,
    resolve_id,
)
from lessons.m13_capstones.c02_research_agent.mcp import Server, Tool, folder_argument


# region: check_quote
def quote_is_real(quote: str, text: str) -> bool:
    return len(quote.split()) >= 3 and normalize(quote) in normalize(text)


# endregion


# region: notebook_tools
def notebook_server(folder: Path = ARCHIVE, plain: bool = False) -> Server:
    documents = load_archive(folder)
    notes: list[tuple[str, str]] = []

    def save_quote(id: str, quote: str) -> str:
        id = resolve_id(id, documents, forgiving=not plain)
        if not quote_is_real(quote, documents[id].text):
            raise ValueError(f"Rejected: those words are not in '{id}'. Copy one sentence exactly.")
        note = (id, normalize(quote))
        if note in notes:
            return f"You already saved this quote as note {notes.index(note) + 1}."
        notes.append(note)
        return f"Saved as note {len(notes)}, from {id}."

    return Server(
        "notebook",
        [
            Tool(
                "save_quote",
                "Save a sentence that helps to answer the question, copied word for word.",
                {"id": "the id of the document", "quote": "the exact sentence"},
                save_quote,
            )
        ],
    )


# endregion

if __name__ == "__main__":
    notebook_server(folder_argument(), plain="--plain" in sys.argv).serve()
