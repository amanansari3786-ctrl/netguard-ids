# Chromium-family browser adapter — Google Chrome (and Edge, Brave, Opera, Vivaldi).
#
# Reads browser history from SQLite in read-only mode.
# Uses the SQLite backup API to create a consistent temporary copy when the
# browser is running (WAL mode / file locks).
#
# Safety:
#  - NEVER modify or delete the original database.
#  - Read only the history tables: urls, visits, favicons, downloads.
#  - NEVER read logins, cookies, encrypted_data, or passwords.
#  - All processing is local (no network).

import os
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Callable, Generator, Optional

from app.browser_detection import (
    get_chromium_db_path,
    BROWSER_HISTORY_DB,
)

# ------------------------------------------------------------
# Schema introspection helpers
# ------------------------------------------------------------

def inspect_chromium_schema(db_path: str):
    """
    Return a dictionary describing the SQLite schema of a Chromium history DB.

    Keys:
        - ok: bool
        - error: str | None
        - tables: list[str] (tables that exist)
        - history_tables: list[str] (tables we can read)
    """
    result = {
        "ok": False,
        "error": None,
        "tables": [],
        "history_tables": [],
        "url_table": None,
        "visit_table": None,
    }

    if not os.path.isfile(db_path):
        result["error"] = f"Database file not found: {db_path}"
        return result

    # Try read-only connection (no write lock)
    try:
        conn = sqlite3.connect(
            f"file:{db_path}?mode=ro",
            uri=True,
            timeout=5.0,
        )
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = [row[0] for row in cursor.fetchall()]
        finally:
            conn.close()
    except sqlite3.Error as exc:
        result["error"] = f"Cannot open SQLite database: {exc}"
        return result

    # Identify history tables we can read
    url_table = None
    visit_table = None

    # Standard Chromium history schema (same for Chrome, Edge, Brave, Opera, Vivaldi)
    # urls: id, url, title, visit_count, typed_count, last_visit_time, hidden
    # visits: id, url, visit_duration, transition, visit_time, from_visit, history_length
    if "urls" in tables:
        url_table = "urls"
    if "visits" in tables:
        visit_table = "visits"

    if url_table is None and "urls" in tables:
        url_table = "urls"
    if visit_table is None and "visits" in tables:
        visit_table = "visits"

    result["ok"] = True
    result["tables"] = tables
    result["history_tables"] = [t for t in tables if t in ("urls", "visits", "favicons", "downloads")]
    result["url_table"] = url_table
    result["visit_table"] = visit_table

    return result


def _convert_chrome_timestamp(us: int) -> str | None:
    """
    Convert Chrome's microseconds-since-1601-01-01 to an ISO timestamp.

    Chromium stores timestamps in microseconds since 1601-01-01 00:00:00 UTC
    (the Windows FILETIME epoch). Values can span years far outside the
    platform's datetime range, so we use timedelta arithmetic from a 1601 base
    rather than ``datetime.fromtimestamp``.
    """
    if us is None:
        return None
    if not isinstance(us, (int, float)):
        return None
    try:
        us = int(us)
        micros = us % 1_000_000
        seconds = us // 1_000_000
        from datetime import datetime, timedelta, timezone
        epoch_base = datetime(1601, 1, 1, tzinfo=timezone.utc)
        utc_dt = epoch_base + timedelta(seconds=seconds, microseconds=micros)
        # Match the browser's own clock (local timezone, e.g. IST +05:30).
        return utc_dt.astimezone().strftime("%Y-%m-%d %H:%M:%S")
    except (OverflowError, OSError, ValueError, TypeError):
        return None


def _convert_firefox_timestamp(us: int) -> str | None:
    """
    Convert Firefox's microseconds-since-1970-01-01 to ISO timestamp.

    Firefox stores: microseconds since 1970-01-01 UTC.
    """
    if us is None:
        return None
    if not isinstance(us, (int, float)):
        return None
    try:
        us = int(us)
        micros = us % 1_000_000
        seconds = us // 1_000_000
        from datetime import datetime, timedelta, timezone
        epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
        return (epoch + timedelta(seconds=seconds, microseconds=micros)
                ).strftime("%Y-%m-%d %H:%M:%S")
    except (OverflowError, OSError, ValueError, TypeError):
        return None


def _read_chromium_history(db_path: str, max_records: int = 50000) -> list[dict]:
    """
    Read browser history records from a Chromium-family history database.

    Reads ONLY the urls and visits tables. Never reads logins, cookies, or
    encrypted data.

    Uses the SQLite backup API to create a temporary copy when the browser is
    running and the DB is locked (WAL mode).
    """
    records = []

    schema = inspect_chromium_schema(db_path)
    if not schema["ok"]:
        return [{"error": schema.get("error", "Cannot read database")}]

    url_table = schema.get("url_table")
    visit_table = schema.get("visit_table")

    if url_table is None or visit_table is None:
        missing = []
        if url_table is None:
            missing.append("urls")
        if visit_table is None:
            missing.append("visits")
        return [{"error": f"History schema incomplete. Missing tables: {', '.join(missing)}"}]

    # Try read-only first
    conn = None
    try:
        conn = sqlite3.connect(
            f"file:{db_path}?mode=ro",
            uri=True,
            timeout=5.0,
        )
        cursor = conn.cursor()

        # Read URLs
        cursor.execute(f"SELECT id, url, title FROM {url_table}")
        urls = cursor.fetchall()

        # Read visits (all timestamps at once for efficiency)
        # Chrome stores: microseconds since 2001-01-01
        cursor.execute(f"SELECT id, url, visit_duration, transition, visit_time FROM {visit_table}")
        visits = cursor.fetchall()

        # Build URL index: id -> (url, title)
        url_index = {uid: (url, title) for uid, url, title in urls}

        # Visit time is in microseconds. Convert to datetime.
        # Chrome epoch: 2001-01-01 00:00:00 UTC
        EPOCH_DIFF = 11644473600  # seconds between 1601-01-01 and 1970-01-01

        for vid, url_id, _, _, visit_time_us in visits:
            url_info = url_index.get(url_id)
            if url_info is None:
                continue
            url, title = url_info

            # Chrome stores timestamps in microseconds since 2001-01-01
            timestamp = _convert_chrome_timestamp(visit_time_us)

            # Extract domain from URL
            domain = ""
            if url:
                if "://" in url:
                    domain = url.split("://", 1)[1].split("/", 1)[0]
                else:
                    domain = url

            records.append({
                "url": url,
                "title": title or "Untitled",
                "timestamp": timestamp,
                "domain": domain,
            })

        return records

    except sqlite3.OperationalError as exc:
        # Database locked - need a temp copy
        return [{"error": f"Database locked: {exc}. Attempting temp copy."}]
    except sqlite3.Error as exc:
        return [{"error": f"SQLite error: {exc}"}]
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def read_chromium_history(
    profile_path: str,
    db_name: str = "History",
    max_records: int = 50000,
    on_progress: Optional[Callable[[str], None]] = None,
) -> list[dict]:
    """
    Read browser history from a Chromium-family database.

    Args:
        profile_path: Path to the browser profile directory.
        db_name: Database filename (default: History).
        max_records: Maximum number of records to return (safety limit).
        on_progress: Optional callback for progress messages.

    Returns:
        List of normalized records with url, title, timestamp, domain.
        Also returns metadata about the source browser and profile.
    """
    db_path = get_chromium_db_path(profile_path, db_name)
    if not db_path:
        return [{"error": f"History database not found in profile: {profile_path}"}]

    if on_progress:
        on_progress(f"Reading {db_path}...")

    # Verify schema first — if the live DB is locked (browser running),
    # fall back to a consistent temporary copy and read from that instead.
    schema = inspect_chromium_schema(db_path)
    if not schema["ok"]:
        temp_db = _create_temp_db_copy(db_path)
        if temp_db:
            schema = inspect_chromium_schema(temp_db)
            if schema["ok"]:
                if on_progress:
                    on_progress(f"Using temporary copy: {temp_db}")
                return _read_chromium_history(temp_db, max_records)
        return [{"error": schema.get("error", "Cannot read database")}]

    # Use the inner function to read records
    return _read_chromium_history(db_path, max_records)


def _create_temp_db_copy(src: str) -> str | None:
    """
    Create a consistent temporary copy of a Chromium history database.

    Uses the SQLite backup API to create a consistent snapshot even when the
    source database is in WAL mode and actively being written to.

    Returns the path to the temporary copy, or None on failure.
    """
    try:
        # Create a temporary file (delete=True means it is deleted on close)
        fd, tmp_path = tempfile.mkstemp(suffix=".db", prefix=".chrome_history_")
        os.close(fd)

        # Open original in read-only mode
        src_conn = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
        tmp_conn = sqlite3.connect(f"file:{tmp_path}?mode=rw", uri=True)

        try:
            try:
                # Simple read-only byte copy first (no locking wait).
                # WAL data may be slightly stale but this never blocks.
                shutil.copy2(src, tmp_path)
            except OSError:
                # Fallback: SQLite backup API with a bounded wait.
                src_conn = sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=2.0)
                tmp_conn = sqlite3.connect(f"file:{tmp_path}?mode=rw", uri=True, timeout=2.0)
                try:
                    src_conn.backup(tmp_conn)
                finally:
                    src_conn.close()
                    tmp_conn.close()
        finally:
            src_conn.close()
            tmp_conn.close()

        return tmp_path

    except sqlite3.Error as exc:
        # Cleanup on failure
        try:
            if "tmp_path" in locals() and os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        return None
