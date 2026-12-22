"""Phase 6: multi-device comparison and investigator roles.

Additive only:
  investigators(username TEXT PK, role TEXT, created_at TEXT)
  case_notes(id INTEGER PK, case_id TEXT, author TEXT, note TEXT, created_at TEXT)
Roles: admin (all), investigator (all except user management), viewer (read-only).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.core.paths import evidence_db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS investigators (
    username   TEXT PRIMARY KEY,
    role       TEXT NOT NULL DEFAULT 'investigator',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS case_notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id    TEXT NOT NULL,
    author     TEXT NOT NULL,
    note       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""
ROLES = {"admin", "investigator", "viewer"}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(evidence_db_path()))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def role_of(username: str) -> str:
    with _connect() as conn:
        row = conn.execute("SELECT role FROM investigators WHERE username=?",
                           (username or "",)).fetchone()
        return row["role"] if row else ("admin" if not row else "investigator")


def set_role(username: str, role: str) -> None:
    if role not in ROLES:
        raise ValueError(f"role must be one of {sorted(ROLES)}")
    with _connect() as conn:
        conn.execute(
            "INSERT INTO investigators (username,role,created_at) VALUES (?,?,?) "
            "ON CONFLICT(username) DO UPDATE SET role=excluded.role",
            (username, role, _now()),
        )


def add_case_note(case_id: str, author: str, note: str) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO case_notes (case_id,author,note,created_at) VALUES (?,?,?,?)",
            (case_id, author, note, _now()),
        )


def case_notes(case_id: str) -> list[dict[str, Any]]:
    with _connect() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM case_notes WHERE case_id=? ORDER BY id", (case_id,))]


def compare_case_evidence(case_id: str) -> dict[str, Any]:
    """Compare timelines of all evidence linked to a case (read-only)."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT ce.case_id, ce.evidence_id, e.original_name, e.total_records, "
            "e.browser_name, MIN(r.timestamp) AS first_seen, MAX(r.timestamp) AS last_seen, "
            "COUNT(r.id) AS parsed_records "
            "FROM case_evidence ce JOIN evidence e ON e.id=ce.evidence_id "
            "LEFT JOIN evidence_records r ON r.evidence_id=e.id "
            "WHERE ce.case_id=? GROUP BY ce.evidence_id ORDER BY ce.linked_at",
            (case_id,),
        ).fetchall()
        devices = [dict(r) for r in rows]
        dom = conn.execute(
            "SELECT r.domain, COUNT(*) n, COUNT(DISTINCT r.evidence_id) devices "
            "FROM evidence_records r JOIN case_evidence ce ON ce.evidence_id=r.evidence_id "
            "WHERE ce.case_id=? AND r.domain != '' "
            "GROUP BY r.domain ORDER BY devices DESC, n DESC LIMIT 50", (case_id,)
        ).fetchall()
    return {
        "devices": devices,
        "shared_domains": [dict(d) for d in dom if d["devices"] > 1],
        "all_domains": [dict(d) for d in dom],
    }
