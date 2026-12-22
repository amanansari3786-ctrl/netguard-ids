"""Phase 2: investigation cases + chain-of-custody audit log.

Additive only. Creates:
  cases(case_id TEXT PK, title, status, investigator, notes, created_at, updated_at)
  case_evidence(case_id, evidence_id, linked_at, PRIMARY KEY(case_id,evidence_id))
  custody_log(id INTEGER PK AUTOINCREMENT, evidence_id, case_id, action,
              actor, detail, timestamp)
Existing rows/tables are never modified.
"""
from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from app.core.paths import evidence_db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    case_id      TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'open',
    investigator TEXT NOT NULL DEFAULT '',
    notes        TEXT NOT NULL DEFAULT '',
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS case_evidence (
    case_id     TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    linked_at   TEXT NOT NULL,
    PRIMARY KEY (case_id, evidence_id)
);
CREATE TABLE IF NOT EXISTS custody_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    evidence_id TEXT NOT NULL,
    case_id     TEXT NOT NULL DEFAULT '',
    action      TEXT NOT NULL,
    actor       TEXT NOT NULL DEFAULT '',
    detail      TEXT NOT NULL DEFAULT '',
    timestamp   TEXT NOT NULL
);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(evidence_db_path()))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_case(title: str, investigator: str = "", notes: str = "") -> str:
    if not title.strip():
        raise ValueError("Case title is required")
    cid = uuid.uuid4().hex[:12].upper()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO cases (case_id,title,status,investigator,notes,created_at,updated_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (cid, title.strip(), "open", investigator, notes, _now(), _now()),
        )
    return cid


def list_cases() -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM cases ORDER BY created_at DESC").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["evidence_count"] = conn.execute(
                "SELECT COUNT(*) FROM case_evidence WHERE case_id=?", (r["case_id"],)
            ).fetchone()[0]
            out.append(d)
        return out


def get_case(case_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM cases WHERE case_id=?", (case_id,)).fetchone()
        return dict(row) if row else None


def set_status(case_id: str, status: str) -> None:
    allowed = {"open", "in_progress", "closed"}
    if status not in allowed:
        raise ValueError(f"status must be one of {sorted(allowed)}")
    with _connect() as conn:
        conn.execute("UPDATE cases SET status=?, updated_at=? WHERE case_id=?",
                     (status, _now(), case_id))


def add_note(case_id: str, note: str) -> None:
    with _connect() as conn:
        row = conn.execute("SELECT notes FROM cases WHERE case_id=?", (case_id,)).fetchone()
        if not row:
            raise ValueError("case not found")
        merged = (row["notes"] + "\n" + note).strip()
        conn.execute("UPDATE cases SET notes=?, updated_at=? WHERE case_id=?",
                     (merged, _now(), case_id))


def link_evidence(case_id: str, evidence_id: str, actor: str = "") -> None:
    with _connect() as conn:
        conn.execute("INSERT OR IGNORE INTO case_evidence VALUES (?,?,?)",
                     (case_id, evidence_id, _now()))
        conn.execute(
            "INSERT INTO custody_log (evidence_id,case_id,action,actor,detail,timestamp) "
            "VALUES (?,?,?,?,?,?)",
            (evidence_id, case_id, "linked_to_case", actor, f"Linked to case {case_id}", _now()),
        )


def log_action(evidence_id: str, action: str, actor: str = "",
               case_id: str = "", detail: str = "") -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO custody_log (evidence_id,case_id,action,actor,detail,timestamp) "
            "VALUES (?,?,?,?,?,?)",
            (evidence_id, case_id, action, actor, detail, _now()),
        )


def custody_for(evidence_id: str) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM custody_log WHERE evidence_id=? ORDER BY id", (evidence_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def evidence_for_case(case_id: str) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT e.* FROM case_evidence ce JOIN evidence e ON e.id=ce.evidence_id "
            "WHERE ce.case_id=? ORDER BY ce.linked_at", (case_id,)
        ).fetchall()
        return [dict(r) for r in rows]
