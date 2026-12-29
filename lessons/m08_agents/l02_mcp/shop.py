"""The thing our MCP server exposes: a pretend bike shop, as plain Python.

Nothing in this file knows about MCP. It is the "existing system" (a database, an
API, a folder of files) that you want a model to be able to use. ``server.py`` wraps
it from scratch and ``sdk_server.py`` wraps it with the official SDK.
"""

from __future__ import annotations

import csv
import io
import json

FILES = {
    "prices.json": '{"helmet": 45, "bell": 8, "lock": 25, "pump": 19}',
    "orders/march.csv": (
        "date,product,quantity\n2026-03-02,helmet,2\n2026-03-09,bell,5\n"
        "2026-03-17,lock,1\n2026-03-28,helmet,1"
    ),
    "orders/april.csv": (
        "date,product,quantity\n2026-04-03,pump,3\n2026-04-11,lock,2\n2026-04-20,bell,10"
    ),
    "notes.md": (
        "- Pumps were out of stock all of March.\n"
        "- From May, helmets go up to 49 euros.\n"
        "- Ask Jo about the missing invoice for the April locks."
    ),
}
MIME_TYPES = {"json": "application/json", "csv": "text/csv", "md": "text/markdown"}


def get_price(product: str) -> dict:
    """Look up the current price of one product, in euros."""
    prices = json.loads(FILES["prices.json"])
    if product not in prices:
        raise ValueError(f"Unknown product '{product}'. Products: {', '.join(prices)}.")
    return {"product": product, "price_eur": prices[product]}


def monthly_revenue(month: str) -> dict:
    """Add up the value of every order in one month (march or april), in euros."""
    path = f"orders/{month.lower()}.csv"
    if path not in FILES:
        raise ValueError(f"No orders for '{month}'. Months on file: march, april.")
    prices = json.loads(FILES["prices.json"])
    orders = list(csv.DictReader(io.StringIO(FILES[path])))
    total = sum(int(order["quantity"]) * prices[order["product"]] for order in orders)
    return {"month": month.lower(), "orders": len(orders), "revenue_eur": total}
