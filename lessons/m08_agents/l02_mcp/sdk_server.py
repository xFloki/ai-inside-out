"""The same shop server, written with the official MCP Python SDK.

    uv run python -m lessons.m08_agents.l02_mcp.sdk_server      # waits for a client on stdin

Compare it with ``server.py``: the SDK reads the type hints and docstrings to build the
tool list, answers ``server/discover``, validates arguments, and also speaks the older
handshake-based protocol revisions. The messages on the wire are the same kind.
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from lessons.m08_agents.l02_mcp import shop

# region: sdk_server
server = MCPServer(
    "corner-bike-shop",
    version="1.0.0",
    instructions="Prices and orders of the Corner Bike Shop. Amounts are in euros.",
)


# A decorator registers a function. Its signature and docstring become the tool's schema.
@server.tool()
def get_price(product: str) -> dict:
    """Look up the current price of one product, in euros."""
    try:
        return shop.get_price(product)
    except ValueError as error:
        raise ToolError(str(error)) from error  # an expected failure: the model may read it


@server.tool()
def monthly_revenue(month: str) -> dict:
    """Add up the value of every order in one month (march or april), in euros."""
    try:
        return shop.monthly_revenue(month)
    except ValueError as error:
        raise ToolError(str(error)) from error


@server.resource("shop://notes.md", mime_type="text/markdown")
def notes() -> str:
    """Mara's notes."""
    return shop.FILES["notes.md"]


if __name__ == "__main__":
    server.run("stdio")
# endregion
