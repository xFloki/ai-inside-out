"""The archive server again, written with the official MCP Python SDK.

    uv run python -m lessons.m13_capstones.c02_research_agent.with_libraries

It offers the same two tools under the same names, so the agent can use it in place of
``archive_server.py`` and does not notice. That is what a protocol is for.
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from lessons.m13_capstones.c02_research_agent.archive import load_archive, resolve_id, search
from lessons.m13_capstones.c02_research_agent.archive_server import clear_hit
from lessons.m13_capstones.c02_research_agent.mcp import folder_argument

documents = load_archive(folder_argument())

# region: sdk
server = MCPServer("archive", version="1.0.0")


@server.tool()
def search_archive(query: str) -> str:
    """Find documents by keywords. Returns up to 3 documents, not their full text."""
    hits = search(query, documents)
    return "\n".join(clear_hit(d, query) for d, _ in hits) or "No document shares a word with it."


@server.tool()
def read_document(id: str) -> str:
    """Open one document and read its full text."""
    try:
        document = documents[resolve_id(id, documents)]
    except ValueError as error:
        raise ToolError(str(error)) from error  # the model reads this and can try again
    return f"{document.title} ({document.kind}, {document.date})\n\n{document.text}"


if __name__ == "__main__":
    server.run("stdio")
# endregion
