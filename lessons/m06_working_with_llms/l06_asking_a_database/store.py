"""A small database for an online game store. Every customer, game and order is invented.

It has the traps real databases have: a country is a code, a price is in cents, an order can be
refunded or canceled, and a game with many reviews appears many times when tables are joined.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

import numpy as np

GAMES = (
    ("Dragon Tax Returns", "rpg", 3999),
    ("The Eleventh Side Quest", "rpg", 5999),
    ("Goblin With a Mortgage", "rpg", 2499),
    ("Potion Seller Deluxe", "rpg", 1999),
    ("Sword of Mild Discomfort", "rpg", 4999),
    ("Double Jump Academy", "platform", 1499),
    ("Mind the Spikes", "platform", 999),
    ("Moving Platform, Why", "platform", 1999),
    ("Ice Level Again", "platform", 1299),
    ("Blue Shell Therapy", "racing", 4499),
    ("Last Lap Regret", "racing", 2999),
    ("Kart Insurance", "racing", 1999),
    ("Drift Into Debt", "racing", 3499),
    ("Block That Never Comes", "puzzle", 799),
    ("Push the Crate", "puzzle", 499),
    ("One More Lever", "puzzle", 999),
    ("Sokoban for Managers", "puzzle", 1499),
    ("Peaceful Until Turn Nine", "strategy", 5499),
    ("Just One More Turn", "strategy", 4999),
    ("Sheep for Wood", "strategy", 2999),
)
FIRST = "Ana Bruno Carla Diego Elena Felix Greta Hugo Irene Jonas Karin Luis Marta Nils Olga Pablo"
LAST = "Alba Becker Costa Dupont Esposito Fischer Garcia Hughes Moreau Novak Pereira Ricci Silva"
COUNTRIES = ("ES", "FR", "DE", "PT", "IT", "GB")

# region: schema
SCHEMA = """\
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, email TEXT, country TEXT, joined TEXT);
CREATE TABLE games (id INTEGER PRIMARY KEY, title TEXT, genre TEXT, price INTEGER);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
  game_id INTEGER REFERENCES games(id), ordered TEXT, price INTEGER, status TEXT);
CREATE TABLE reviews (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
  game_id INTEGER REFERENCES games(id), stars INTEGER);"""

NOTES = """\
customers.country is a two-letter code: ES Spain, FR France, DE Germany, PT Portugal, IT Italy, \
GB United Kingdom.
customers.joined and orders.ordered are dates written as YYYY-MM-DD.
games.genre is one of rpg, platform, racing, puzzle, strategy.
games.price is the price today, in euro cents. orders.price is what was paid, in euro cents.
orders.status is paid, refunded or canceled. Only paid orders count as sales.
reviews.stars goes from 1 to 5."""
# endregion


def build(path: Path | str, seed: int = 0) -> None:
    """Write the database to ``path``. The same seed always gives the same rows."""
    rng = np.random.default_rng(seed)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    names = [f"{first} {last}" for first in FIRST.split() for last in LAST.split()]
    start = date(2025, 1, 1)

    def day(first: int, last: int) -> str:
        return (start + timedelta(days=int(rng.integers(first, last)))).isoformat()

    for i, index in enumerate(rng.permutation(len(names))[:80], start=1):
        email = names[index].lower().replace(" ", ".") + "@mail.example"
        country = str(rng.choice(COUNTRIES, p=[0.3, 0.2, 0.18, 0.12, 0.12, 0.08]))
        row = (i, names[index], email, country, day(0, 600))
        db.execute("INSERT INTO customers VALUES (?, ?, ?, ?, ?)", row)
    for i, (title, genre, price) in enumerate(GAMES, start=1):
        db.execute("INSERT INTO games VALUES (?, ?, ?, ?)", (i, title, genre, price))

    # Customers 71 to 80 never buy, and nobody has bought the last game yet.
    popular = rng.dirichlet(np.ones(len(GAMES) - 1) * 2)
    for i in range(1, 401):
        customer = int(rng.integers(1, 71))
        game = int(rng.choice(len(GAMES) - 1, p=popular)) + 1
        price = GAMES[game - 1][2]
        paid = price if rng.random() < 0.7 else price * 3 // 4  # some were bought on sale
        status = str(rng.choice(["paid", "refunded", "canceled"], p=[0.8, 0.12, 0.08]))
        row = (i, customer, game, day(180, 720), paid, status)
        db.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", row)
    for i in range(1, 151):
        stars = int(rng.choice([1, 2, 3, 4, 5], p=[0.08, 0.12, 0.2, 0.35, 0.25]))
        row = (i, int(rng.integers(1, 71)), int(rng.integers(1, len(GAMES) + 1)), stars)
        db.execute("INSERT INTO reviews VALUES (?, ?, ?, ?)", row)
    db.commit()
    db.close()


def sample_rows(path: Path | str, n: int = 3) -> str:
    """The first rows of every table, as text for the prompt."""
    db = sqlite3.connect(path)
    parts = []
    for table in ("customers", "games", "orders", "reviews"):
        rows = db.execute(f"SELECT * FROM {table} ORDER BY id LIMIT {n}").fetchall()
        parts.append(f"First rows of {table}:\n" + "\n".join(map(str, rows)))
    db.close()
    return "\n".join(parts)
