"""SQLite-Speicher: merkt sich, wann ein Inserat zuerst und zuletzt zu sehen war."""
from __future__ import annotations

import os
import sqlite3

from .models import Listing

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    id TEXT PRIMARY KEY, deal TEXT NOT NULL, title TEXT NOT NULL, price REAL NOT NULL, size REAL NOT NULL,
    rooms REAL, zip TEXT NOT NULL, place TEXT NOT NULL, url TEXT NOT NULL, source TEXT NOT NULL,
    features TEXT NOT NULL, special TEXT NOT NULL, initial_price REAL NOT NULL,
    first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_last_seen ON listings (last_seen);
"""
KEEP_DAYS = 365


class Store:
    def __init__(self, path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc) -> None:
        self.conn.close()

    def upsert(self, listings: list[Listing], today: str) -> None:
        self.conn.executemany(
            """INSERT INTO listings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET title=excluded.title, price=excluded.price, size=excluded.size,
                 rooms=excluded.rooms, zip=excluded.zip, place=excluded.place, features=excluded.features,
                 special=excluded.special, last_seen=excluded.last_seen""",
            [(x.id, x.deal, x.title, x.price, x.size, x.rooms, x.zip, x.place, x.url, x.source,
              " ".join(x.features), x.special, x.initial_price or x.price, x.first_seen or today, x.last_seen or today)
             for x in listings])
        self.conn.execute("DELETE FROM listings WHERE last_seen < date(?, ?)", (today, f"-{KEEP_DAYS} days"))
        self.conn.commit()

    def load(self, today: str, days: int) -> list[Listing]:
        rows = self.conn.execute("SELECT * FROM listings WHERE last_seen >= date(?, ?)", (today, f"-{days} days"))
        return [Listing(
            deal=r["deal"], title=r["title"], price=r["price"], size=r["size"], rooms=r["rooms"], zip=r["zip"],
            place=r["place"], url=r["url"], source=r["source"], features=r["features"].split(), special=r["special"],
            first_seen=r["first_seen"], last_seen=r["last_seen"], initial_price=r["initial_price"],
            sources=[r["source"]]) for r in rows]
