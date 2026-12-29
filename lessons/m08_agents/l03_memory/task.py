"""The long task this lesson runs: a customer of the Corner Bike Shop asks seven things.

The first message states two facts (a budget and a helmet size). The next five make the
assistant read files, which is what fills a context window in practice: tool results. The
last message asks for the two facts back. Whether the assistant still has them depends on
the memory policy, and on nothing else.
"""

from __future__ import annotations

from lessons.common.llm import ToolSpec

SYSTEM_PROMPT = (
    "You are the assistant of the Corner Bike Shop. When a question names a file, call the "
    "read_file tool first, every time: never answer about a file from memory, and never "
    "say that you will check. Answer in one or two short sentences."
)

FILES: dict[str, str] = {
    "prices.json": (
        '{"currency": "EUR", "prices": {"helmet": 45, "bell": 8, "lock": 25, "pump": 19, '
        '"front light": 22, "rear light": 14, "bottle cage": 9, "kickstand": 17, '
        '"inner tube": 6, "chain oil": 7, "saddle cover": 12, "phone mount": 21}}'
    ),
    "orders/march.csv": (
        "order_id,date,product,quantity,customer\n"
        "1001,2026-03-02,helmet,2,walk-in\n"
        "1002,2026-03-05,bell,5,Riverside School\n"
        "1003,2026-03-09,lock,1,walk-in\n"
        "1004,2026-03-14,helmet,1,web shop\n"
        "1005,2026-03-21,pump,2,walk-in\n"
        "1006,2026-03-28,front light,3,web shop\n"
    ),
    "orders/april.csv": (
        "order_id,date,product,quantity,customer\n"
        "1007,2026-04-03,pump,3,walk-in\n"
        "1008,2026-04-11,lock,2,web shop\n"
        "1009,2026-04-17,helmet,4,Hill Street Club\n"
        "1010,2026-04-20,bell,10,Riverside School\n"
        "1011,2026-04-25,rear light,2,walk-in\n"
        "1012,2026-04-29,inner tube,6,web shop\n"
    ),
    "notes.md": (
        "# Notes for the team\n\n"
        "- From May 1, helmets go up to 49 euros. Every other price stays.\n"
        "- Schools and clubs get free delivery on orders above 100 euros.\n"
        "- The web shop is closed for maintenance on the first Sunday of each month.\n"
        "- Bells were out of stock until April 12. They are back now.\n"
    ),
    "returns.md": (
        "# Returns\n\n"
        "Unused products can be returned within 30 days with the receipt. Helmets can only "
        "be returned unopened, for safety reasons. Refunds go to the original payment "
        "method within 5 working days. Schools and clubs can exchange sizes for free "
        "within 60 days.\n"
    ),
    "suppliers.md": (
        "# Suppliers\n\n"
        "| Product | Supplier | Delivery to the shop |\n"
        "| --- | --- | --- |\n"
        "| helmet | Casco Norte | 6 working days |\n"
        "| bell, kickstand | Ring & Ride | 3 working days |\n"
        "| lock | Fortis | 10 working days |\n"
        "| pump, inner tube | Aire | 4 working days |\n"
        "| lights | Lumen Works | 8 working days |\n"
    ),
}

READ_FILE = ToolSpec(
    name="read_file",
    description="Read one of the shop's files and return its text.",
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "One of: " + ", ".join(FILES),
            }
        },
        "required": ["path"],
    },
)


def read_file(path: str) -> str:
    """The tool. An unknown path is an answer the model can read, not a crash."""
    if path not in FILES:
        return f"Error: no file named {path!r}. Files: {', '.join(FILES)}"
    return FILES[path]


# What the user says, in order. The facts to remember are in the first message.
USER_TURNS: tuple[str, ...] = (
    "Hi, I am Ada from the Riverside school cycling club. I have 300 euros to spend, and "
    "every helmet I buy must be size S. To start, read prices.json: what does one helmet "
    "cost?",
    "Now open orders/march.csv. What did Riverside School order in March?",
    "Now open orders/april.csv. What did Riverside School order in April?",
    "Now open notes.md. Does the price of helmets change soon?",
    "Now open returns.md. Can I return a helmet?",
    "Now open suppliers.md. Who supplies the helmets, and how long does delivery take?",
    "Thanks. Before I order, remind me: what was my budget, and which helmet size did I need?",
)

FACTS = {"budget": "300", "size": "S"}  # what the last answer has to contain
