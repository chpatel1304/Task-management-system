"""
database.py - SQLite database connection and schema management.
"""
import sqlite3
import os
DB_PATH = os.path.join(os.path.dirname(__file__), "data", "tasks.db")
def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory set to Row."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    """Create tables if they do not already exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT    NOT NULL,
                description TEXT    DEFAULT '',
                status      TEXT    NOT NULL DEFAULT 'pending'
                                    CHECK(status IN ('pending','in_progress','completed')),
                priority    TEXT    NOT NULL DEFAULT 'medium'
                                    CHECK(priority IN ('low','medium','high')),
                due_date    TEXT,
                created_at  TEXT    NOT NULL
                                    DEFAULT (datetime('now','localtime'))
            )
        """)
        conn.commit()