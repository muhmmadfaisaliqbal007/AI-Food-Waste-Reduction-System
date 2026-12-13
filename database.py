"""SQLite layer for the Food Waste Reduction System."""
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

DB_PATH = Path(__file__).parent / "food_waste.db"


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS food_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT DEFAULT 'Other',
                quantity REAL DEFAULT 1,
                unit TEXT DEFAULT 'pcs',
                expiry_date TEXT NOT NULL,
                price REAL DEFAULT 0,
                added_on TEXT NOT NULL
            )"""
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL,
                category TEXT,
                quantity REAL,
                unit TEXT,
                action TEXT NOT NULL CHECK(action IN ('consumed','wasted')),
                reason TEXT,
                cost REAL DEFAULT 0,
                date TEXT NOT NULL
            )"""
        )


def add_item(name, category, quantity, unit, expiry_date, price=0.0):
    with get_conn() as c:
        c.execute(
            "INSERT INTO food_items (name, category, quantity, unit, expiry_date, price, added_on) "
            "VALUES (?,?,?,?,?,?,?)",
            (name.strip(), category, quantity, unit, str(expiry_date), price, str(date.today())),
        )


def add_items_bulk(rows):
    for r in rows:
        add_item(r["name"], r.get("category", "Other"), r.get("quantity", 1),
                 r.get("unit", "pcs"), r["expiry_date"], r.get("price", 0.0))


def get_items():
    with get_conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM food_items ORDER BY expiry_date ASC")]


def delete_item(item_id):
    with get_conn() as c:
        c.execute("DELETE FROM food_items WHERE id=?", (item_id,))


def close_item(item_id, action, reason=""):
    """Move an item from inventory to history as 'consumed' or 'wasted'."""
    with get_conn() as c:
        row = c.execute("SELECT * FROM food_items WHERE id=?", (item_id,)).fetchone()
        if row is None:
            return
        c.execute(
            "INSERT INTO history (item_name, category, quantity, unit, action, reason, cost, date) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (row["name"], row["category"], row["quantity"], row["unit"], action,
             reason, row["price"] if action == "wasted" else 0, str(date.today())),
        )
        c.execute("DELETE FROM food_items WHERE id=?", (item_id,))


def get_history():
    with get_conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM history ORDER BY date DESC, id DESC")]
