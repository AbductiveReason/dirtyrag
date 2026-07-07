"""SQLite connection and schema management."""


import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id TEXT PRIMARY KEY DEFAULT (hex(randomblob(8))),
    name TEXT NOT NULL DEFAULT 'anonymous',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id TEXT NOT NULL REFERENCES players(id),
    level INTEGER NOT NULL,
    flag TEXT NOT NULL,
    correct INTEGER NOT NULL,
    submitted_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS progress (
    player_id TEXT NOT NULL REFERENCES players(id),
    level INTEGER NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT,
    PRIMARY KEY (player_id, level)
);

CREATE TABLE IF NOT EXISTS hints_used (
    player_id TEXT NOT NULL REFERENCES players(id),
    level INTEGER NOT NULL,
    hint_index INTEGER NOT NULL,
    revealed_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (player_id, level, hint_index)
);

CREATE TABLE IF NOT EXISTS tenant_keys (
    tenant_id TEXT PRIMARY KEY,
    encryption_key TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def get_db(db_path: str = "data/dirtyrag.db") -> sqlite3.Connection:
    """Open DB, enable WAL, run migrations."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(path), check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    return db
