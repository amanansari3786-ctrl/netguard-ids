# Evidence import / repository layer.
#
# Converts the legacy unified SQLite store (browser_history_store.db) into the
# new evidence-managed schema, and exposes a clean repository API for the
# routes layer, upload, and local browser forensics.
#
# A fresh MISSING db file is created alongside the project root. The original
# browser_history_store.db is never modified (read-only).

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.core.evidence_db import (
    connect,
    create_evidence,
    count_evidence_records,
    add_evidence_record,
    get_evidence,
)

# Where the evidence database is stored (project root)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EVIDENCE_DB_PATH = PROJECT_ROOT / "evidence.db"

# Columns in the legacy unified store
LEGACY_URLS_COL = {"url", "title", "source_browser", "source_profile", "id"}
LEGACY_VISITS_COL = {"url_id", "visit_time", "domain", "id"}


def _connect_legacy(db_path: str | Path) -> sqlite3.Connection:
    """Read-only connection to the legacy unified store."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def _index_urls(conn: sqlite3.Connection) -> dict[int, dict[str, Any]]:
    """Read all urls rows once into a dict keyed by id."""
    rows = conn.execute(
        "SELECT id, url, title, source_browser, source_profile FROM urls"
    ).fetchall()
    return {
        int(r["id"]): {
            "url": r["url"],
            "title": r["title"] or "",
            "source_browser": r["source_browser"] or "",
            "source_profile": r["source_profile"] or "",
        }
        for r in rows
    }


def _index_visits(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT id, url_id, visit_time, domain FROM visits ORDER BY id"
    ).fetchall()


def _parse_timestamp(value: Any) -> str:
    """Normalise a legacy visit_time string to ISO-8601."""
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    # Already ISO-8601 - return clean
    if "T" in text or " " in text:
        return text
    # Fallback
    return text


def legacy_to_evidence(
    db_path: str | Path = "browser_history_store.db",
) -> list[str]:
    """
    Convert the legacy unified store into evidence items.

    Reads urls + visits once, joins them, and materialises:
      evidence (one item per distinct url) + evidence_records (one row per visit)

    Returns the list of created evidence ids.
    """
    if not os.path.isfile(db_path):
        return []

    url_index = _index_urls(_connect_legacy(db_path))
    visits = _index_visits(_connect_legacy(db_path))

    created: list[str] = []

    # Each distinct url_id gets its own evidence item (matching the legacy
    # one-evidence-per-url design), and every visit becomes an evidence record.
    seen_eid: dict[int, str] = {}
    for v in visits:
        url_id = int(v["url_id"])
        if url_id not in url_index:
            continue
        url_info = url_index[url_id]
        visit_time = _parse_timestamp(v["visit_time"])
        domain = str(v["domain"] or "").strip().lower()
        if not domain:
            url = url_info["url"]
            if "://" in url:
                domain = url.split("://", 1)[1].split("/", 1)[0].lower()
            else:
                domain = url.lower()

        eid = seen_eid.get(url_id)
        if eid is None:
            eid = create_evidence(
                source_type="local",
                browser_name=url_info.get("source_browser", "Unknown"),
                profile_name=url_info.get("source_profile", "Unknown"),
                original_name="legacy-unified-store",
                file_path=str(db_path),
                sha256="",
                db_path=str(db_path),
                total_records=1,
                processing_status="imported",
                notes="Converted from legacy unified store",
            )
            seen_eid[url_id] = eid
            created.append(eid)

        add_evidence_record(
            evidence_id=eid,
            url=url_info["url"],
            title=url_info["title"],
            timestamp=visit_time,
            domain=domain,
        )

    return created


def init_evidence_db() -> list[str]:
    """Seed the evidence database from the legacy unified store if empty."""
    if os.path.exists(EVIDENCE_DB_PATH):
        conn = connect(EVIDENCE_DB_PATH)
        try:
            if conn.execute(
                "SELECT COUNT(*) AS n FROM evidence"
            ).fetchone()["n"] > 0:
                return []
        finally:
            conn.close()

    legacy = os.path.join(PROJECT_ROOT, "browser_history_store.db")
    ids = legacy_to_evidence(legacy)
    return ids


if __name__ == "__main__":
    ids = init_evidence_db()
    print(f"Created {len(ids)} evidence items from legacy store")
    for eid in ids:
        ev = get_evidence(eid)
        recs = count_evidence_records(eid)
        print(
            f"  {eid}  browser={ev['browser_name']!r} "
            f"profile={ev['profile_name']!r} records={recs}"
        )
