# Mozilla Firefox browser adapter.
#
# Reads browser history from the places.sqlite database in read-only mode.
# Uses the SQLite backup API to create a consistent temporary copy when the
# browser is running.
#
# Safety:
#  - NEVER modify or delete the original database.
#  - Read only the history tables: moz_places, moz_historyvisits, moz_bookmarks.
#  - NEVER read logins, cookies, encrypted_data, or passwords.
#  - All processing is local (no network).

import os
import shutil
import sqlite3
import tempfile
from typing import Callable, Optional

from app.browser_detection import get_firefox_db_path
from app.adapters.chromium import inspect_chromium_schema


def _convert_firefox_timestamp(us: int) -> str | None:
    """
    Convert Firefox's microseconds-since-1970-01-01 to an ISO timestamp.

    Firefox stores: microseconds since 1970-01-01 UTC.
    Uses timedelta arithmetic to avoid platform datetime-range limits.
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
        utc_dt = epoch + timedelta(seconds=seconds, microseconds=micros)
        # Show the SAME clock the browser shows: convert UTC to the machine's
        # local timezone (e.g. IST +05:30). Firefox UI displays local time.
        return utc_dt.astimezone().strftime("%Y-%m-%d %H:%M:%S")
    except (OverflowError, OSError, ValueError, TypeError):
        return None


def inspect_firefox_schema(db_path: str):
    """
    Return a dictionary describing the SQLite schema of a Firefox places database.

    Keys:
        - ok: bool
        - error: str | None
        - tables: list[str]
        - history_tables: list[str]
    """
    result = {
        "ok": False,
        "error": None,
        "tables": [],
        "history_tables": [],
    }

    if not os.path.isfile(db_path):
        result["error"] = f"Database file not found: {db_path}"
        return result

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

    # Standard Firefox places schema
    history_tables = []
    if "moz_places" in tables:
        history_tables.append("moz_places")
    if "moz_historyvisits" in tables:
        history_tables.append("moz_historyvisits")
    if "moz_bookmarks" in tables:
        history_tables.append("moz_bookmarks")
    if "moz_inputhistory" in tables:
        history_tables.append("moz_inputhistory")

    result["ok"] = True
    result["tables"] = tables
    result["history_tables"] = history_tables

    return result


def _read_firefox_history(db_path: str, max_records: int = 50000) -> list[dict]:
    """
    Read browser history records from a Firefox places.sqlite database.

    Reads ONLY the history tables: moz_places, moz_historyvisits, moz_bookmarks.
    Never reads logins, cookies, encrypted_data, or passwords.
    """
    records = []

    schema = inspect_firefox_schema(db_path)
    if not schema["ok"]:
        return [{"error": schema.get("error", "Cannot read database")}]

    tables = schema.get("tables", [])

    # Check required tables
    if "moz_places" not in tables:
        return [{"error": "Database schema missing moz_places table"}]
    if "moz_historyvisits" not in tables:
        return [{"error": "Database schema missing moz_historyvisits table"}]

    # Try read-only first
    try:
        conn = sqlite3.connect(
            f"file:{db_path}?mode=ro",
            uri=True,
            timeout=5.0,
        )
        cursor = conn.cursor()

        # Read places
        cursor.execute("SELECT id, url, title, visit_count, frecency, guid FROM moz_places")
        places = cursor.fetchall()

        # Read visits — place_id is the FK to moz_places (from_visit is NOT the place)
        cursor.execute("SELECT id, place_id, visit_date, visit_type, session FROM moz_historyvisits")
        visits = cursor.fetchall()

        # Build place index: id -> (url, title, visit_count)
        place_index = {pid: (url, title, vc) for pid, url, title, vc, _, _ in places}

        for vid, place_id, visit_date_us, visit_type, session in visits:
            place_info = place_index.get(place_id)
            if place_info is None:
                continue
            url, title, vc = place_info

            timestamp = _convert_firefox_timestamp(visit_date_us)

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
                "visit_count": vc,
            })

        # Limit records
        limited = records[:max_records]
        if len(records) > max_records:
            limited.append({"note": f"Showing first {max_records} of {len(records)} records"})

        return limited

    except sqlite3.OperationalError as exc:
        return [{"error": f"Database locked: {exc}. Attempting temp copy."}]
    except sqlite3.Error as exc:
        return [{"error": f"SQLite error: {exc}"}]
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def read_firefox_history(
    profile_path: str,
    max_records: int = 50000,
    on_progress: Optional[Callable[[str], None]] = None,
) -> list[dict]:
    """
    Read browser history from a Firefox places.sqlite database.

    Args:
        profile_path: Path to the Firefox profile directory.
        max_records: Maximum number of records to return.
        on_progress: Optional callback for progress messages.

    Returns:
        List of normalized records with url, title, timestamp, domain.
    """
    db_path = get_firefox_db_path(profile_path, "places.sqlite")
    if not db_path:
        return [{"error": f"places.sqlite not found in profile: {profile_path}"}]

    if on_progress:
        on_progress(f"Reading {db_path}...")

    # Verify schema first
    schema = inspect_firefox_schema(db_path)
    if not schema["ok"]:
        return [{"error": schema.get("error", "Cannot read database")}]

    # Check if the database is locked
    locked = False
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=3.0)
        conn.close()
    except sqlite3.OperationalError:
        locked = True

    if locked:
        if on_progress:
            on_progress("Database is locked (Firefox running). Creating temporary copy...")
        temp_db_path = _create_temp_db_copy(db_path)
        if temp_db_path is None:
            return [{"error": "Failed to create a consistent copy. Please close Firefox and try again."}]
        db_path = temp_db_path
        if on_progress:
            on_progress(f"Using temporary copy: {db_path}")

    try:
        conn = sqlite3.connect(
            f"file:{db_path}?mode=ro",
            uri=True,
            timeout=10.0,
        )
        cursor = conn.cursor()
        records: list[dict] = []

        # Read places
        cursor.execute("SELECT id, url, title, visit_count, frecency, guid FROM moz_places")
        places = cursor.fetchall()

        # Read visits — place_id is the FK to moz_places
        cursor.execute("SELECT id, place_id, visit_date, visit_type, session FROM moz_historyvisits")
        visits = cursor.fetchall()

        place_index = {pid: (url, title, vc) for pid, url, title, vc, _, _ in places}

        for vid, place_id, visit_date_us, visit_type, session in visits:
            place_info = place_index.get(place_id)
            if place_info is None:
                continue
            url, title, vc = place_info

            timestamp = _convert_firefox_timestamp(visit_date_us)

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
                "visit_count": vc,
            })

        limited = records[:max_records]
        if len(records) > max_records:
            limited.append({"note": f"Showing first {max_records} of {len(records)} records"})

        return limited

    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _create_temp_db_copy(src: str) -> str | None:
    """Create a consistent temporary copy of the database using SQLite backup API."""
    try:
        fd, tmp_path = tempfile.mkstemp(suffix=".db", prefix=".firefox_history_")
        os.close(fd)

        src_conn = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
        tmp_conn = sqlite3.connect(f"file:{tmp_path}?mode=rw", uri=True)

        try:
            src_conn.backup(tmp_conn)
        finally:
            src_conn.close()
            tmp_conn.close()

        return tmp_path

    except sqlite3.Error as exc:
        try:
            if "tmp_path" in locals() and os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        return None
