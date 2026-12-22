# Unified Evidence Management Database.
#
# This database is the single source of truth for evidence in the platform.
# It stores two things:
#
#  1. EVIDENCE items  (one row per analysis run / upload / import):
#       - unique evidence id
#       - source type (local vs external vs test)
#       - browser name + profile
#       - original filename
#       - SHA-256 hash (computed at import)
#       - import timestamp
#       - total records + processing status
#
#  2. EVIDENCE_RECORDS (one row per browsing event attached to an evidence):
#       - url, title, timestamp (ISO UTC), domain
#       - unique record id
#       - foreign key to the parent evidence
#       - hash of the canonical record line (per-row integrity)
#
# Design rules:
#   - Every evidence item gets a UUID-style id. Never reuse ids.
#   - Records are never logically deleted; they are only attached to evidence.
#   - The same source file imported twice creates TWO separate evidence items
#     and TWO separate record sets (no cross-contamination, no duplicates).
#   - Original uploaded files are never modified or deleted.
#
# The existing `browser_history_store.db` is kept as the legacy unified
# evidence store for backward compatibility with the original project.

import hashlib
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# Canonical schema versions
SCHEMA_VERSION = 1

# Where the evidence database is stored
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
from app.core.paths import evidence_db_path as _configured_db_path, ROOT

EVIDENCE_DB_PATH = _configured_db_path()  # test isolation via FORENSICS_TEST_DB

# Allow tests / import layers to override the path temporarily.
# NOTE: only ONE override is active at a time. It is set by `_set_evidence_db`
# and cleared by `_clear_evidence_db`. All connections are opened to the
# override path, so write functions always touch the same database.
_EVIDENCE_DB_OVERRIDE: Optional[Path] = None


# ------------------------------------------------------------
# EVIDENCE table
# ------------------------------------------------------------
EVIDENCE_SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
    id              TEXT PRIMARY KEY,          -- uuid
    source_type     TEXT NOT NULL,             -- local | external_upload | test
    browser_name    TEXT NOT NULL DEFAULT '',  -- Google Chrome / Firefox / ...
    profile_name    TEXT NOT NULL DEFAULT '',  -- profile basename
    original_name   TEXT NOT NULL DEFAULT '',  -- original uploaded file name
    db_path         TEXT NOT NULL DEFAULT '',  -- derived history db path
    file_path       TEXT NOT NULL DEFAULT '',  -- preserved copy of uploaded file
    sha256          TEXT NOT NULL DEFAULT '',  -- file sha256 hex (upper)
    import_timestamp TEXT NOT NULL,            -- UTC ISO-8601
    total_records   INTEGER NOT NULL DEFAULT 0,
    processing_status TEXT NOT NULL DEFAULT 'pending', -- pending | imported | error
    notes           TEXT NOT NULL DEFAULT '',  -- processing notes / errors
    created_at      TEXT NOT NULL              -- ISO-8601
);

CREATE INDEX IF NOT EXISTS idx_evidence_browser
    ON evidence (browser_name, profile_name);
CREATE INDEX IF NOT EXISTS idx_evidence_source
    ON evidence (source_type, import_timestamp);
CREATE INDEX IF NOT EXISTS idx_evidence_file
    ON evidence (file_path, original_name);
"""

# ------------------------------------------------------------
# EVIDENCE_RECORDS table
# ------------------------------------------------------------
RECORD_SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence_records (
    id              TEXT PRIMARY KEY,          -- uuid
    evidence_id     TEXT NOT NULL,             -- FK -> evidence.id
    url             TEXT NOT NULL,             -- canonical url
    title           TEXT NOT NULL DEFAULT '',  -- page title
    timestamp       TEXT NOT NULL,             -- ISO-8601 UTC
    domain          TEXT NOT NULL DEFAULT '',  -- host (lowercased)
    record_hash     TEXT NOT NULL DEFAULT '',  -- sha256 of canonical line
    created_at      TEXT NOT NULL              -- ISO-8601
);

CREATE INDEX IF NOT EXISTS idx_record_evidence
    ON evidence_records (evidence_id);
CREATE INDEX IF NOT EXISTS idx_record_url
    ON evidence_records (url);
"""

# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _new_id() -> str:
    return uuid.uuid4().hex


def _record_hash(url: str, timestamp: str, domain: str) -> str:
    """SHA-256 of the canonical evidence record line."""
    payload = f"{url}\n{timestamp}\n{domain}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest().upper()


def _get_evidence_db_path() -> Path:
    """Return the absolute evidence.db path (honouring override)."""
    if _EVIDENCE_DB_OVERRIDE is not None:
        return _EVIDENCE_DB_OVERRIDE
    return EVIDENCE_DB_PATH


def connect(evidence_db: str | Path = "evidence.db") -> sqlite3.Connection:
    """Open a fresh connection and initialise the evidence schema.

    The *evidence_db* argument is resolved against the override path first,
    then against the project root. Always returns a connection that has the
    EVIDENCE schema applied.
    """
    path = Path(evidence_db)
    if not path.is_absolute():
        if _EVIDENCE_DB_OVERRIDE is not None:
            path = _EVIDENCE_DB_OVERRIDE / path
        else:
            path = PROJECT_ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(EVIDENCE_SCHEMA)
    conn.executescript(RECORD_SCHEMA)
    conn.commit()
    return conn


def create_evidence(
    *,
    source_type: str,
    browser_name: str = "",
    profile_name: str = "",
    original_name: str = "",
    file_path: str = "",
    sha256: str = "",
    db_path: str = "",
    total_records: int = 0,
    processing_status: str = "pending",
    notes: str = "",
) -> str:
    """Insert a new evidence item. Returns the new evidence id."""
    conn = sqlite3.connect(str(_get_evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        # Ensure the schema exists
        conn.executescript(EVIDENCE_SCHEMA)
        conn.commit()
        eid = _new_id()
        conn.execute(
            """INSERT INTO evidence
               (id, source_type, browser_name, profile_name, original_name,
                file_path, sha256, db_path, total_records,
                processing_status, import_timestamp, notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                eid, source_type, browser_name, profile_name, original_name,
                file_path, sha256, db_path, total_records,
                processing_status, _now_iso(), notes, _now_iso(),
            ),
        )
        conn.commit()
        return eid
    finally:
        conn.close()


def get_evidence(evidence_id: str) -> Optional[sqlite3.Row]:
    conn = sqlite3.connect(str(_get_evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            "SELECT * FROM evidence WHERE id = ?", (evidence_id,)
        ).fetchone()
    finally:
        conn.close()


def list_evidence(
    source_type: Optional[str] = None,
    browser_name: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
) -> list[sqlite3.Row]:
    conn = sqlite3.connect(str(_get_evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        sql = "SELECT * FROM evidence WHERE 1=1"
        params: list[Any] = []
        if source_type:
            sql += " AND source_type = ?"
            params.append(source_type)
        if browser_name:
            sql += " AND (browser_name = ? OR browser_name = '')"
            params.append(browser_name)
        if status:
            sql += " AND processing_status = ?"
            params.append(status)
        sql += " ORDER BY import_timestamp DESC LIMIT ?"
        params.append(limit)
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def get_evidence_records(evidence_id: str) -> list[sqlite3.Row]:
    conn = sqlite3.connect(str(_get_evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            "SELECT * FROM evidence_records WHERE evidence_id = ? ORDER BY id",
            (evidence_id,),
        ).fetchall()
    finally:
        conn.close()


def add_evidence_record(
    evidence_id: str,
    url: str,
    title: str = "",
    timestamp: str = "",
    domain: str = "",
) -> str:
    """Insert one evidence record. Returns the new record id."""
    conn = sqlite3.connect(str(_get_evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        # Initialise schema
        conn.executescript(RECORD_SCHEMA)
        conn.commit()
        rid = _new_id()
        conn.execute(
            """INSERT INTO evidence_records
               (id, evidence_id, url, title, timestamp, domain, record_hash, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                rid, evidence_id, url, title, timestamp, domain,
                _record_hash(url, timestamp, domain), _now_iso(),
            ),
        )
        conn.commit()
        return rid
    finally:
        conn.close()


def count_evidence_records(evidence_id: str) -> int:
    conn = sqlite3.connect(str(_get_evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            "SELECT COUNT(*) AS n FROM evidence_records WHERE evidence_id = ?",
            (evidence_id,),
        ).fetchone()["n"]
    finally:
        conn.close()


# Backwards-compatible aliases used by app/routes.py.
# These wrappers read the single "latest evidence item" instead of doing a
# full aggregation. Kept for drop-in compatibility with legacy routes.
def _latest_evidence_id(conn: sqlite3.Connection) -> Optional[str]:
    row = conn.execute(
        "SELECT id FROM evidence ORDER BY import_timestamp DESC LIMIT 1"
    ).fetchone()
    return row["id"] if row else None


def count_records(conn: sqlite3.Connection) -> int:
    """Backwards-compatible: total evidence records in the latest evidence."""
    eid = _latest_evidence_id(conn)
    if eid is None:
        return 0
    return count_evidence_records(eid)


def get_stats(conn: sqlite3.Connection) -> dict:
    """Backwards-compatible: URLs/visits/domains for the latest evidence."""
    eid = _latest_evidence_id(conn)
    if eid is None:
        return {"urls": 0, "visits": 0, "domains": 0}
    return {
        "urls": 0,
        "visits": count_evidence_records(eid),
        "domains": 0,
    }


def sha256_of_visits(conn: sqlite3.Connection) -> str:
    return ""


def get_source_summary(conn: sqlite3.Connection) -> list[dict]:
    return []
