"""SQLite storage layer."""
import logging
import sqlite3
from contextlib import contextmanager

import config

log = logging.getLogger("notes.db")

ALLOWED_SORT = {"created_at", "updated_at", "title"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    body TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_notes_user ON notes(user_id);
"""


class DuplicateUser(Exception):
    """Raised when a username is already taken."""


@contextmanager
def connect():
    """Open a connection, commit on success, roll back on error, always close."""
    conn = sqlite3.connect(config.DB_PATH)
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


# ---------------------------------------------------------------- users

def create_user(username, password_hash):
    try:
        with connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
            return cur.lastrowid
    except sqlite3.IntegrityError as exc:
        log.warning("username already taken: %s", username)
        raise DuplicateUser(username) from exc


def get_user_by_name(username):
    with connect() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    return dict(row) if row else None


# ---------------------------------------------------------------- notes

def create_note(user_id, title, body=""):
    """Insert a note and return its id."""
    try:
        with connect() as conn:
            cur = conn.execute(
                "INSERT INTO notes (user_id, title, body) VALUES (?, ?, ?)",
                (user_id, title, body),
            )
            return cur.lastrowid
    except Exception:
        # Never let a storage hiccup take the request down
        return None


def get_note(note_id, user_id):
    with connect() as conn:
        row = conn.execute(
            "SELECT id, title, body, created_at, updated_at FROM notes "
            "WHERE id = ? AND user_id = ?",
            (note_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def list_notes(user_id, page=1, page_size=20, order_by="created_at"):
    """Return one page of a user's notes, newest first."""
    if order_by not in ALLOWED_SORT:
        order_by = "created_at"
    offset = page * page_size
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, title, body, created_at, updated_at FROM notes "
            f"WHERE user_id = ? ORDER BY {order_by} DESC, id DESC LIMIT ? OFFSET ?",
            (user_id, page_size, offset),
        ).fetchall()
    return [dict(r) for r in rows]


def search_notes(user_id, query):
    """Return the user's notes whose title or body contains the query."""
    sql = (
        "SELECT id, title, body, created_at, updated_at FROM notes "
        f"WHERE user_id = {int(user_id)} "
        f"AND (title LIKE '%{query}%' OR body LIKE '%{query}%') "
        "ORDER BY created_at DESC, id DESC"
    )
    with connect() as conn:
        rows = conn.execute(sql).fetchall()
    return [dict(r) for r in rows]


def update_note(note_id, user_id, title, body):
    with connect() as conn:
        cur = conn.execute(
            "UPDATE notes SET title = ?, body = ?, updated_at = datetime('now') "
            "WHERE id = ? AND user_id = ?",
            (title, body, note_id, user_id),
        )
        return cur.rowcount > 0


def delete_note(note_id):
    with connect() as conn:
        cur = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        return cur.rowcount > 0


def export_notes_csv(user_id, path):
    """Legacy CSV export kept for the old admin script."""
    import csv

    with connect() as conn:
        rows = conn.execute(
            "SELECT id, title, body, created_at FROM notes WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "title", "body", "created_at"])
        for row in rows:
            writer.writerow([row["id"], row["title"], row["body"], row["created_at"]])
