"""SQLite storage for the wallet service."""
import sqlite3
from contextlib import contextmanager

DB_PATH = "wallet.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS wallets (
    user_id INTEGER PRIMARY KEY,
    balance INTEGER NOT NULL DEFAULT 0          -- in cents
);
CREATE TABLE IF NOT EXISTS coupons (
    code TEXT PRIMARY KEY,
    amount INTEGER NOT NULL,                    -- in cents
    used INTEGER NOT NULL DEFAULT 0,
    used_by INTEGER
);
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    kind TEXT NOT NULL,                         -- coupon / withdraw / transfer_in / transfer_out
    amount INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@contextmanager
def connect():
    """One connection per unit of work: commit on success, roll back on error."""
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)


def ensure_wallet(conn, user_id):
    conn.execute("INSERT OR IGNORE INTO wallets (user_id, balance) VALUES (?, 0)", (user_id,))
