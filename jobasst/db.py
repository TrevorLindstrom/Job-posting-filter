"""SQLite storage. One file at data/jobasst.db. Creating the connection
also creates the tables on first run."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source        TEXT NOT NULL,
    external_id   TEXT NOT NULL,
    url           TEXT,
    title         TEXT,
    company       TEXT,
    location      TEXT,
    remote        INTEGER DEFAULT 0,
    description   TEXT,
    salary        TEXT,
    posted_at     TEXT,
    fetched_at    TEXT DEFAULT (datetime('now')),
    status        TEXT DEFAULT 'new',   -- new | scored | pursue | skip | duplicate
    saved         INTEGER DEFAULT 0,    -- 1 = bookmarked "save for later"
    UNIQUE(source, external_id)
);

CREATE TABLE IF NOT EXISTS matches (
    job_id    INTEGER PRIMARY KEY REFERENCES jobs(id) ON DELETE CASCADE,
    score     INTEGER,
    reasons   TEXT,
    model     TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS drafts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id     INTEGER REFERENCES jobs(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL,            -- resume | cover_letter
    content    TEXT,
    status     TEXT DEFAULT 'draft',     -- draft | approved | rejected
    model      TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    reviewed_at TEXT,
    UNIQUE(job_id, kind)
);

CREATE TABLE IF NOT EXISTS applications (
    job_id       INTEGER PRIMARY KEY REFERENCES jobs(id) ON DELETE CASCADE,
    status       TEXT DEFAULT 'shortlisted',
    -- shortlisted | drafting | ready | submitted | rejected | offer | withdrawn
    notes        TEXT,
    submitted_at TEXT,
    updated_at   TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS llm_calls (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    stage       TEXT,
    job_id      INTEGER,
    model       TEXT,
    tokens_in   INTEGER,
    tokens_out  INTEGER,
    cache_read  INTEGER,
    created_at  TEXT DEFAULT (datetime('now'))
);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    """Add columns introduced after a database was first created."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(jobs)").fetchall()]
    if "saved" not in cols:
        conn.execute("ALTER TABLE jobs ADD COLUMN saved INTEGER DEFAULT 0")
        conn.commit()


@contextmanager
def session():
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
