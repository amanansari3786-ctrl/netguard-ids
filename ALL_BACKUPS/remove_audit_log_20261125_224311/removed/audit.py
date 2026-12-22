"""Phase 8: audit log of security-relevant actions (additive)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.core.paths import evidence_db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_log (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    actor     TEXT NOT NULL DEFAULT '',
    action    TEXT NOT NULL,
    detail    TEXT NOT NULL DEFAULT ''
);
"""


def log(actor: str, action: str, detail: str = "") -> None:
    conn = sqlite3.connect(str(evidence_db_path()))
    try:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT INTO audit_log (timestamp,actor,action,detail) VALUES (?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"),
             actor, action, detail[:500]),
        )
        conn.commit()
    finally:
        conn.close()


def recent(limit: int = 100) -> list[dict[str, Any]]:
    conn = sqlite3.connect(str(evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        return [dict(r) for r in conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))]
    finally:
        conn.close()
