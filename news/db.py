"""
SQLite persistence for the news pipeline.

Deliberately no ORM: the schema is small, the stdlib ``sqlite3`` module is
zero-dependency, and a single file DB (``data/news/news.db``) is the right weight
for a thesis / single-node deployment. ``init_db()`` is idempotent, so it doubles
as the migration step - importing this module never creates anything; you call
``init_db()`` explicitly (the pipeline and API both do on startup).

Schema
------
sources           - where articles come from (NewsAPI query, RSS feed, ...)
articles          - one row per de-duplicated article
classifications   - one row per article: Protest / Non-Protest + confidence
protest_events    - structured extraction for articles classified Protest
processing_logs   - per-article, per-stage audit trail (ingest/classify/extract)
pipeline_runs     - one row per scheduler/manual pipeline execution
"""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    kind        TEXT NOT NULL,              -- 'newsapi' | 'rss'
    ref         TEXT NOT NULL,              -- query string or feed url
    language    TEXT,
    enabled     INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT NOT NULL,
    UNIQUE(kind, ref)
);

CREATE TABLE IF NOT EXISTS articles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id     INTEGER REFERENCES sources(id),
    url           TEXT NOT NULL,
    url_hash      TEXT NOT NULL UNIQUE,     -- dedupe key (sha1 of normalized url)
    content_hash  TEXT,                     -- sha1 of title+desc, near-dup guard
    title         TEXT,
    description   TEXT,
    content       TEXT,
    author        TEXT,
    source_name   TEXT,                     -- outlet name as reported by provider
    published_at  TEXT,                     -- ISO8601 UTC
    image_url     TEXT,
    language      TEXT,
    raw_json      TEXT,                     -- original provider payload
    fetched_at    TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'pending',  -- pending|classified|failed
    retries       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_articles_status    ON articles(status);
CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published_at);
CREATE INDEX IF NOT EXISTS idx_articles_contenth  ON articles(content_hash);

CREATE TABLE IF NOT EXISTS classifications (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id    INTEGER NOT NULL UNIQUE REFERENCES articles(id) ON DELETE CASCADE,
    label         TEXT NOT NULL,            -- 'protest' | 'non-protest'
    protest_prob  REAL NOT NULL,            -- blended probability [0,1]
    confidence    REAL NOT NULL,            -- |prob-0.5|*2, how decisive
    method        TEXT NOT NULL,            -- 'muril+lexicon' | 'lexicon' | 'llm'
    keywords      TEXT,                     -- json list of matched protest terms
    reasoning     TEXT,                     -- optional free text
    classified_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS protest_events (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id     INTEGER NOT NULL UNIQUE REFERENCES articles(id) ON DELETE CASCADE,
    location       TEXT,
    latitude       REAL,
    longitude      REAL,
    event_date     TEXT,
    organizations  TEXT,                    -- json list
    parties        TEXT,                    -- json list
    participants   INTEGER,                 -- estimated headcount, nullable
    protest_type   TEXT,                    -- strike|rally|demonstration|blockade|sit-in|march
    main_issue     TEXT,
    violence_level TEXT,                    -- peaceful|minor|violent|unknown
    extracted_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_location ON protest_events(location);
CREATE INDEX IF NOT EXISTS idx_events_date     ON protest_events(event_date);

CREATE TABLE IF NOT EXISTS processing_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id  INTEGER REFERENCES articles(id) ON DELETE CASCADE,
    stage       TEXT NOT NULL,              -- ingest|classify|extract|reprocess
    status      TEXT NOT NULL,              -- success|failed|skipped
    message     TEXT,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_logs_created ON processing_logs(created_at);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    trigger       TEXT NOT NULL,            -- 'schedule' | 'manual'
    started_at    TEXT NOT NULL,
    finished_at   TEXT,
    fetched       INTEGER DEFAULT 0,
    new_articles  INTEGER DEFAULT 0,
    classified    INTEGER DEFAULT 0,
    protest_found INTEGER DEFAULT 0,
    errors        INTEGER DEFAULT 0,
    note          TEXT
);
"""


def utcnow():
    """ISO8601 UTC timestamp, second precision (sortable, comparable as text)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect():
    """Open a connection with sane defaults (FK enforcement, WAL, row dicts)."""
    os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def cursor():
    """Transactional cursor: commits on success, rolls back on error."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create all tables + indexes if absent. Safe to call repeatedly."""
    with cursor() as conn:
        conn.executescript(SCHEMA)


# --- small helpers used across the pipeline ----------------------------------

def get_or_create_source(conn, name, kind, ref, language=None):
    """Return sources.id for (kind, ref), inserting the row if it's new."""
    row = conn.execute(
        "SELECT id FROM sources WHERE kind=? AND ref=?", (kind, ref)).fetchone()
    if row:
        return row["id"]
    cur = conn.execute(
        "INSERT INTO sources(name, kind, ref, language, enabled, created_at) "
        "VALUES (?,?,?,?,1,?)", (name, kind, ref, language, utcnow()))
    return cur.lastrowid


def log(conn, article_id, stage, status, message=None):
    """Append a processing_logs row (used for the audit trail / reprocessing)."""
    conn.execute(
        "INSERT INTO processing_logs(article_id, stage, status, message, created_at)"
        " VALUES (?,?,?,?,?)", (article_id, stage, status, message, utcnow()))


def jdump(value):
    """json.dumps that tolerates None and non-ASCII (Nepali) safely."""
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False)


def jload(text, default=None):
    if not text:
        return default
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return default


if __name__ == "__main__":
    init_db()
    print(f"Initialized news DB at {config.DB_PATH}")
