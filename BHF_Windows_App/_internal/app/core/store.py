# Unified SQLite evidence store.
#
# One database file that holds history imported from either Chromium or
# Firefox in a single relational schema.  The join key used by the browser
# native query is exposed as a view:
#
#   SELECT v.*, u.title, u.url
#   FROM visits v
#   JOIN urls u ON u.id = v.url
#
# This mirrors exactly the requirement: browser visits are joined to URLs by
# `visit.url == urls.id` (stored as url_id -> urls.id).
#
# Source browsers are tagged per record so analysis and reports can show,
# "these records came from Chrome", independent of the underlying database
# schema.  Every operation opens its own SQLite connection and closes it
# immediately -- there is never a module-global connection, which keeps the
# store fully thread-safe under Flask's concurrent request handling.

from __future__ import annotations

import hashlib
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Iterable, Optional

# Canonical column names in stored rows (used for the join).
URL_ID = "url_id"
URL_URL = "url"
URL_TITLE = "title"
VISIT_ID = "visit_id"
VISIT_URL = "visit_url"   # id of the url row this visit belongs to
VISIT_TIME = "visit_time"
VISIT_DOMAIN = "domain"
SRC_BROWSER = "source_browser"
SRC_PROFILE = "source_profile"


SCHEMA = """
CREATE TABLE IF NOT EXISTS urls (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    url           TEXT NOT NULL UNIQUE,
    title         TEXT NOT NULL DEFAULT '',
    source_browser TEXT NOT NULL DEFAULT '',
    source_profile TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS visits (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    url_id    INTEGER NOT NULL,
    visit_time TEXT NOT NULL,
    domain    TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (url_id) REFERENCES urls(id) ON DELETE CASCADE
);

-- Helper view that reproduces the browser-native join
--   SELECT v.*, u.title, u.url FROM visits v JOIN urls u ON u.id = v.url
CREATE VIEW IF NOT EXISTS joined_history AS
    SELECT v.id AS visit_id,
           u.id AS url_id,
           u.url AS url,
           u.title AS title,
           v.visit_time AS visit_time,
           v.domain AS domain,
           u.source_browser AS source_browser,
           u.source_profile AS source_profile
    FROM visits v
    JOIN urls u ON u.id = v.url_id;
"""


def _connect(db_path: str | Path) -> sqlite3.Connection:
    """Open a fresh, thread-safe SQLite connection."""
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


# Backwards-compatible alias used by app/routes.py.
connect = _connect
connect_store = _connect


def _normalize_url(url: str) -> str:
    u = url.strip()
    if not u:
        return ""
    from urllib.parse import urlparse
    p = urlparse(u)
    if p.scheme:
        return p.geturl().split("#")[0].split("?")[0]
    return u


def insert_urls(
    db_path: str | Path,
    urls: Iterable[dict],
    source_browser: str,
    source_profile: str,
) -> int:
    """Insert (deduplicated) URL rows. Returns number inserted."""
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        n = 0
        for item in urls or []:
            url = _normalize_url(str(item.get("url", "")))
            title = str(item.get("title", "") or "").strip()
            if not url:
                continue
            try:
                cur.execute(
                    "INSERT OR IGNORE INTO urls (url, title, source_browser, source_profile)"
                    " VALUES (?, ?, ?, ?)",
                    (url, title, source_browser, source_profile),
                )
                if cur.rowcount > 0:
                    n += 1
            except sqlite3.Error:
                pass
        conn.commit()
        return n
    finally:
        conn.close()


def insert_visits(
    db_path: str | Path,
    visits: Iterable[dict],
    source_browser: str,
    source_profile: str,
) -> int:
    """Insert visit rows (each referencing a url.id)."""
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        n = 0
        for item in visits or []:
            try:
                url_id = int(item.get("url_id") or -1)
                visit_time = str(item.get("visit_time") or "")
                domain = str(item.get("domain") or "")
                if url_id < 0 or not visit_time:
                    continue
                cur.execute(
                    "INSERT OR IGNORE INTO visits (url_id, visit_time, domain)"
                    " VALUES (?, ?, ?)",
                    (url_id, visit_time, domain),
                )
                if cur.rowcount > 0:
                    n += 1
            except (ValueError, TypeError):
                continue
        conn.commit()
        return n
    finally:
        conn.close()


def load_records_into_store(
    db_path: str | Path,
    records: Iterable[dict],
    source_browser: str,
    source_profile: str,
) -> int:
    """Insert a list of normalized records into the unified store.

    URLs are inserted once (dedup); visits reference them.  Returns total
    records inserted (count of URL rows as a summary number).
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        for r in records or []:
            url = str(r.get("url") or "").strip()
            visit_time = str(r.get("visit_time") or "").strip()
            domain = str(r.get("domain") or "").strip()
            title = str(r.get("title") or "").strip()
            if not url or not visit_time:
                continue
            try:
                cur.execute(
                    "INSERT OR IGNORE INTO urls (url, title, source_browser, source_profile)"
                    " VALUES (?, ?, ?, ?)",
                    (url, title, source_browser, source_profile),
                )
                url_row = cur.execute(
                    "SELECT id FROM urls WHERE url = ?", (url,)
                ).fetchone()
                if url_row is None:
                    continue
                uid = int(url_row["id"])
                cur.execute(
                    "INSERT OR IGNORE INTO visits (url_id, visit_time, domain)"
                    " VALUES (?, ?, ?)",
                    (uid, visit_time, domain),
                )
            except sqlite3.Error:
                continue
        conn.commit()
        count = conn.execute("SELECT COUNT(*) AS n FROM urls").fetchone()["n"]
        return count
    finally:
        conn.close()


def query_all(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return all rows from the joined view (visits + url metadata)."""
    return conn.execute(
        "SELECT * FROM joined_history ORDER BY visit_time"
    ).fetchall()


def query_filtered(
    conn: sqlite3.Connection,
    search: str = "",
    start: str = "",
    end: str = "",
    domain: str = "",
) -> list[sqlite3.Row]:
    """Filtered rows from the joined view."""
    sql = "SELECT * FROM joined_history"
    conds = []
    params = []
    if search:
        q = f"%{search.lower()}%"
        conds.append("(lower(url) LIKE lower(?) OR lower(title) LIKE lower(?) OR lower(domain) LIKE lower(?))")
        params.extend([q, q, q])
    if start:
        s = start.strip().replace("T", " ")
        if len(s) == 10:
            s += " 00:00:00"
        conds.append("visit_time >= ?")
        params.append(s)
    if end:
        e = end.strip().replace("T", " ")
        if len(e) == 10:
            e += " 23:59:59"
        conds.append("visit_time <= ?")
        params.append(e)
    if domain:
        conds.append("lower(domain) = lower(?)")
        params.append(domain.lower())
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    sql += " ORDER BY visit_time"
    return conn.execute(sql, params).fetchall()


def count_records(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) AS n FROM joined_history").fetchone()["n"]


def get_stats(conn: sqlite3.Connection) -> dict:
    """Counts: urls, visits, domains."""
    u = conn.execute("SELECT COUNT(*) AS n FROM urls").fetchone()["n"]
    v = conn.execute("SELECT COUNT(*) AS n FROM visits").fetchone()["n"]
    d = conn.execute(
        "SELECT COUNT(DISTINCT domain) AS n FROM visits"
    ).fetchone()["n"]
    return {"urls": u, "visits": v, "domains": d}


def sha256_of_visits(conn: sqlite3.Connection) -> str:
    """SHA-256 of the canonical visit rows (evidence integrity)."""
    h = hashlib.sha256()
    rows = conn.execute(
        "SELECT visit_time, url_id, domain FROM visits ORDER BY visit_time, url_id"
    ).fetchall()
    for r in rows:
        h.update(f"{r[0]}|{r[1]}|{r[2]}".encode("utf-8"))
    return h.hexdigest()


def sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def get_source_summary(conn: sqlite3.Connection) -> list[dict]:
    """Per-source-browser summary."""
    rows = conn.execute(
        "SELECT source_browser, COUNT(*) AS n, COUNT(DISTINCT domain) AS domains,"
        " MIN(visit_time) AS earliest, MAX(visit_time) AS latest"
        " FROM joined_history GROUP BY source_browser"
    ).fetchall()
    out = []
    for r in rows:
        out.append({
            "source_browser": r["source_browser"],
            "record_count": r["n"],
            "unique_domains": r["domains"],
            "earliest": r["earliest"],
            "latest": r["latest"],
        })
    return out
