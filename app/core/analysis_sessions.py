"""Server-side storage for large working record sets (keeps cookies small).

Additive only: CREATE TABLE IF NOT EXISTS. Existing tables untouched.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from app.core.paths import evidence_db_path as _configured_db_path
DB_PATH = _configured_db_path()

SCHEMA = """
CREATE TABLE IF NOT EXISTS analysis_sessions (
    token       TEXT PRIMARY KEY,
    records_json TEXT NOT NULL,
    source_json  TEXT NOT NULL DEFAULT '{}',
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def put_records(records: list[dict], source: dict | None = None) -> str:
    token = uuid.uuid4().hex
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO analysis_sessions (token, records_json, source_json) VALUES (?,?,?)",
            (token, json.dumps(records, default=str), json.dumps(source or {}, default=str)),
        )
        conn.commit()
    finally:
        conn.close()
    return token


def get_records(token: str | None) -> list[dict]:
    if not token:
        return []
    conn = _connect()
    try:
        row = conn.execute(
            "SELECT records_json FROM analysis_sessions WHERE token=?", (token,)
        ).fetchone()
        return json.loads(row["records_json"]) if row else []
    finally:
        conn.close()


def get_source(token: str | None) -> dict:
    if not token:
        return {}
    conn = _connect()
    try:
        row = conn.execute(
            "SELECT source_json FROM analysis_sessions WHERE token=?", (token,)
        ).fetchone()
        return json.loads(row["source_json"]) if row else {}
    finally:
        conn.close()


def drop_records(token: str | None) -> None:
    if not token:
        return
    conn = _connect()
    try:
        conn.execute("DELETE FROM analysis_sessions WHERE token=?", (token,))
        conn.commit()
    finally:
        conn.close()
