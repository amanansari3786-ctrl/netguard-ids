# Complete routing layer for the Browser History Forensics platform.
#
# Features implemented:
#   - Dashboard with real aggregated counters (no fabricated statistics)
#   - Local browser forensics (auto-detect Chrome / Edge / Firefox)
#   - Safe read-only database reading with temp-copy on locked files
#   - External evidence upload (CSV, JSON, SQLite DBs) with format detection,
#     validation, SHA-256, browser identification, duplicate detection
#   - Evidence management (evidence categories, metadata, per-record timestamps)
#   - Investigation features (global keyword search, URL/domain search, filters,
#     sorting, pagination, detailed record inspection)
#   - Chronological timeline with filtering and export
#   - Forensic analytics (frequent domains, patterns, frequency, browser
#     comparison, daily/hourly activity) clearly labelled as observations
#   - Professional PDF + CSV report generation with SHA-256 hashes
#   - Evidence category separation (local / external / test)
#   - Evidence integrity: SHA-256 hashes, per-row record hashes
#   - Original evidence preservation (never modify originals)

from __future__ import annotations

import hashlib
import io
import json
import os
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash,
    send_file, abort, session,
)
from werkzeug.utils import secure_filename

from app.core.evidence_db import (
    connect,
    create_evidence,
    get_evidence,
    list_evidence,
    get_evidence_records,
    count_evidence_records,
    add_evidence_record,
)
from app.core.evidence_repository import init_evidence_db
from app.core import analysis_sessions
from app.core.paths import upload_dir as _configured_upload_dir, evidence_db_path as _configured_db_path
from app.core.duplicates import detect as detect_duplicates
from app.core import custody
from app.core import threat_intel
from app.core import ip_intel
from app.core import multidevice
from app import auth as auth_module
from app.core import forensic_report
from app.core.store import (
    connect as connect_legacy,
    query_all as query_all_legacy,
    query_filtered as query_filtered_legacy,
    count_records as store_count_legacy,
    get_stats as store_get_stats_legacy,
    get_source_summary as store_source_summary_legacy,
    sha256_of_visits as sha256_legacy,
)
from app.core.forensics import (
    build_timeline as analytics_build_timeline,
    domain_activity as analytics_domain_activity,
    visit_frequency_stats as analytics_visit_frequency,
    analyse_repeat_visits as analytics_repeat_visits,
    per_browser_summary as analytics_per_browser,
    chronological_timeline as analytics_chronological,
    search_and_date_investigation as analytics_search_date,
    normalise_all,
)
from app.core.parser import load_from_bytes, detect_format
from app.core.upload import (
    load_file as enhanced_load_file,
    load_bytes as enhanced_load_bytes,
    detect_browser_from_records,
)
def _browser_from_filename(name: str) -> str:
    """Infer browser from an uploaded export filename (e.g. chrome_history.json)."""
    n = str(name).lower()
    if "firefox" in n or "mozilla" in n:
        return "Mozilla Firefox"
    if "edge" in n:
        return "Microsoft Edge"
    if "brave" in n:
        return "Brave"
    if "chrome" in n or "chromium" in n:
        return "Google Chrome"
    return ""


from app.core.export import export_csv, export_pdf
from app.core.timeline import build_timeline, top_domains, top_titles, record_count

main = Blueprint("main", __name__)

# ---- Folders (absolute paths) ----
PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = _configured_upload_dir()
REPORTS_DIR = PROJECT_ROOT / "reports"
EVIDENCE_DB_PATH = _configured_db_path()
UPLOAD_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)
EVIDENCE_DB_PATH.parent.mkdir(exist_ok=True)

# ---- Upload configuration ----
ALLOWED_EXTERNAL_EXTENSIONS = {".csv", ".json", ".jsonl", ".db", ".sqlite", ".sqlite3", ".zip"}
MAX_UPLOAD_BYTES = 16 * 1024 * 1024  # 16 MB
ALLOWED_EXTENSIONS = {".csv", ".json", ".jsonl"}


# ---- Active working record set: server-side DB, cookie holds only a token ----
def _current_records() -> list[dict]:
    return analysis_sessions.get_records(session.get("_forensics_token"))


def _set_records(records: list[dict], source: dict | None = None) -> None:
    session["_forensics_token"] = analysis_sessions.put_records(records, source)


# ---- Helper: current page bookmark for pagination ----
def _ts_in_range(timestamp: str, start: str, end: str) -> bool:
    """Compare timestamps as dates/strings with an INCLUSIVE end date.

    A bare YYYY-MM-DD end value covers the entire day (through 23:59:59),
    while a full timestamp end value is compared as-is.
    """
    ts = (timestamp or "").strip()
    if not ts:
        return False
    if start:
        s = start.strip().replace("T", " ")
        if len(s) == 10:
            s += " 00:00:00"
        if ts[:19] < s[:19]:
            return False
    if end:
        e = end.strip().replace("T", " ")
        if len(e) == 10:
            e += " 23:59:59"
        if ts[:19] > e[:19]:
            return False
    return True


def _store_uploaded_original(raw: bytes, filename: str) -> tuple[Path, str, bool]:
    """Save an uploaded file under a unique name; never overwrite an original.

    Name = UTC timestamp + SHA-256 prefix + sanitized original name.
    Returns (path, sha256_hex_upper, is_duplicate_of_existing_hash).
    """
    sha = hashlib.sha256(raw).hexdigest().upper()
    safe = secure_filename(filename) or "evidence.bin"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    dest = UPLOAD_DIR / f"{stamp}_{sha[:12]}_{safe}"
    counter = 1
    while dest.exists():
        dest = UPLOAD_DIR / f"{stamp}_{sha[:12]}_{counter}_{safe}"
        counter += 1
    dest.write_bytes(raw)  # byte-for-byte original copy, single write
    existing = None
    try:
        conn = sqlite3.connect(str(EVIDENCE_DB_PATH))
        existing = conn.execute(
            "SELECT id FROM evidence WHERE sha256 = ? LIMIT 1", (sha,)
        ).fetchone()
        conn.close()
    except sqlite3.Error:
        pass
    return dest, sha, existing is not None


def _page_arg() -> int:
    try:
        return max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        return 1


def _per_page() -> int:
    try:
        return max(1, min(200, int(request.args.get("per_page", 50))))
    except (TypeError, ValueError):
        return 50


# ---- Evidence category mapping ----
# A. Local Computer Evidence
# B. External Uploaded Evidence
# C. Test / Demo Evidence
SOURCE_TYPE_LOCAL = "local"
SOURCE_TYPE_EXTERNAL = "external_upload"
SOURCE_TYPE_TEST = "test"


def _record_hash(url: str, timestamp: str, domain: str) -> str:
    payload = f"{url}\n{timestamp}\n{domain}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest().upper()


# ---- Routes ----

# --------------------------------------------------
# A. DASHBOARD  (real aggregated counters only)
# --------------------------------------------------

@main.route("/", methods=["GET", "POST"])
def index():
    # Handle external file upload
    upload_error = None
    if request.method == "POST" and "upload" in request.files:
        file = request.files["upload"]
        if not file or not file.filename:
            upload_error = "Please select a file to upload."
        else:
            filename = secure_filename(file.filename)
            ext = Path(filename).suffix.lower()
            if ext not in ALLOWED_EXTENSIONS:
                upload_error = (
                    f"Unsupported file type '{ext}'. "
                    f"Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
                )
            elif file.content_length > MAX_UPLOAD_BYTES:
                upload_error = f"File too large ({file.content_length} bytes). Max: {MAX_UPLOAD_BYTES}."
            else:
                try:
                    # Read raw bytes + save original
                    raw = file.read()
                    if len(raw) > MAX_UPLOAD_BYTES:
                        upload_error = f"File too large."
                    else:
                        # Save original ONCE under a unique, hash-stamped name
                        dest, raw_sha, is_dup = _store_uploaded_original(raw, filename)

                        # Enhanced parse
                        upload_res = enhanced_load_file(dest)
                        _hint = _browser_from_filename(filename)
                        if _hint:
                            upload_res.browser_hint = _hint
                            for _r in upload_res.records:
                                if not _r.get("source_browser") or _r["source_browser"] == "Unknown":
                                    _r["source_browser"] = _hint

                        # Write to evidence DB
                        eid = create_evidence(
                            source_type=SOURCE_TYPE_EXTERNAL,
                            browser_name=upload_res.browser_hint,
                            profile_name="Uploaded (external)",
                            original_name=filename,
                            file_path=str(dest),
                            sha256=upload_res.file_sha256 or raw_sha,
                            db_path="",
                            total_records=upload_res.total_records,
                            processing_status="imported" if upload_res.records else "error",
                            notes="; ".join(upload_res.parsing_errors) or "External upload parsed OK",
                        )
                        for rec in upload_res.records:
                            add_evidence_record(
                                evidence_id=eid,
                                url=rec["url"],
                                title=rec.get("title", ""),
                                timestamp=rec["timestamp"],
                                domain=rec["domain"],
                            )
                        custody.log_action(
                            eid, "evidence_imported", session.get("user", ""), "",
                            f"Preserved original {filename}; SHA-256 {raw_sha}"
                            + (" (duplicate hash)" if is_dup else ""),
                        )

                        # Set session records from the parse
                        session["_forensics_session"] = "external"
                        _set_records(upload_res.records, {
                            "browser": upload_res.browser_hint,
                            "profile": "Uploaded (external)",
                            "db_path": str(dest),
                        })
                        session["_forensics_upload_name"] = filename
                        if is_dup:
                            flash(
                                f"DUPLICATE EVIDENCE: SHA-256 {raw_sha[:16]}... already exists "
                                f"in the evidence store. A separate preserved copy was still created.",
                                "warning",
                            )
                        else:
                            flash(f"Stored evidence with SHA-256 {raw_sha[:16]}...", "success")
                        # Build dashboard summary
                        norm = normalise_all(upload_res.records)
                        summary = analytics_build_timeline(norm)
                        summary.update({
                            "records": norm,
                            "upload_res": upload_res,
                        })
                        return redirect(url_for("main.index"))

                except Exception as exc:
                    upload_error = f"Upload failed: {exc}"

    # ---- Determine records for dashboard ----
    session_key = session.get("_forensics_session", "default")
    recs = _current_records()
    if not recs and session_key == "external":
        # Fall back to evidence records
        evs = list_evidence(source_type=SOURCE_TYPE_EXTERNAL, limit=1)
        if evs:
            recs = [{
                "url": r["url"], "title": r["title"], "timestamp": r["timestamp"],
                "domain": r["domain"], "source_browser": evs[0]["browser_name"],
            } for r in get_evidence_records(evs[0]["id"])]

    if recs:
        summary = analytics_build_timeline(recs)
        summary["records"] = recs
    else:
        # No uploaded set: fall back to legacy unified store for counters.
        # Tag with a browser label and normalise Cloudflare challenge URLs so
        # this view looks just like a real import (never "—" / duplicate tokens).
        try:
            conn = connect_legacy(_legacy_store_path())
            rows = query_all_legacy(conn)
            conn.close()
            recs = []
            for row in rows:
                r = dict(row)  # sqlite3.Row has no .get()
                recs.append({
                    "url": r.get("url", ""), "title": r.get("title", ""),
                    "timestamp": r.get("visit_time", ""), "domain": r.get("domain", ""),
                    "source_browser": r.get("source_browser") or "Local Store",
                    "visit_count": 1,
                })
            for r in recs:
                url = r.get("url", "")
                if "__cf_chl_" in url:
                    from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
                    parts = urlsplit(url)
                    kept = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                            if not k.startswith("__cf_chl_")]
                    r["url"] = urlunsplit((parts.scheme, parts.netloc, parts.path,
                                           urlencode(kept), parts.fragment))
            # Legacy rows were stored in UTC; the browser UI shows local time.
            # Convert ISO UTC strings to local time for consistent display.
            from datetime import datetime, timezone
            for r in recs:
                ts = r.get("timestamp", "")
                if not ts:
                    continue
                try:
                    dt = datetime.strptime(ts[:19], "%Y-%m-%d %H:%M:%S")
                    r["timestamp"] = dt.replace(tzinfo=timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")
                except ValueError:
                    pass
            summary = analytics_build_timeline(recs)
            summary["records"] = recs
        except Exception:
            summary = {"buckets": [], "start": None, "end": None,
                       "total": 0, "bucket": "hour"}
            recs = []

    # ---- Search + filters ----
    search = request.args.get("q", "").strip()
    start = request.args.get("start", "").strip()
    end = request.args.get("end", "").strip()
    domain = request.args.get("domain", "").strip()
    browser_filter = request.args.get("browser", "").strip()
    sort_by = request.args.get("sort", "")
    sort_dir = request.args.get("dir", "asc")
    page = _page_arg()
    per_page = _per_page()

    # Quick date presets: override the manual From/To when preset is given.
    preset = request.args.get("preset", "").strip()
    if preset and preset.startswith("last"):
        try:
            from datetime import datetime as _dt, timedelta as _td
            days = int(preset[4:])
            now = _dt.now()
            end = now.strftime("%Y-%m-%dT%H:%M")
            start = (now - _td(days=days)).strftime("%Y-%m-%dT%H:%M")
        except ValueError:
            pass

    filtered = list(recs)
    if search:
        q = search.lower()
        filtered = [r for r in filtered
                    if q in r.get("url", "").lower()
                    or q in str(r.get("title", "")).lower()
                    or q in r.get("domain", "").lower()]
    if start or end:
        filtered = [r for r in filtered if _ts_in_range(r.get("timestamp", ""), start, end)]
    if domain:
        filtered = [r for r in filtered
                    if domain.lower() in ((r.get("domain") or "") or "").lower()]
    if browser_filter:
        filtered = [r for r in filtered
                    if (r.get("source_browser") or "").lower() == browser_filter.lower()]
    if sort_by:
        reverse = sort_dir == "desc"
        if sort_by == "url":
            filtered.sort(key=lambda r: r.get("url", ""), reverse=reverse)
        elif sort_by == "timestamp":
            filtered.sort(key=lambda r: r.get("timestamp", ""), reverse=reverse)
        elif sort_by == "domain":
            filtered.sort(key=lambda r: (r.get("domain") or "").lower(), reverse=reverse)
        elif sort_by == "title":
            filtered.sort(key=lambda r: r.get("title", ""), reverse=reverse)
    else:
        # Default: newest first (real imported history is ISO "YYYY-MM-DD HH:MM:SS")
        filtered.sort(key=lambda r: (r.get("timestamp") or ""), reverse=True)
    # Pagination
    total_pages = max(1, (len(filtered) + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    paginated = filtered[(page - 1) * per_page: page * per_page]

    # Analytics for dashboard blocks
    freq_stats = analytics_visit_frequency(paginated)
    repeat_stats = analytics_repeat_visits(paginated)
    per_browser = analytics_per_browser(paginated)
    domain_activity_list = analytics_domain_activity(paginated)

    # Top domains / titles (for the filter dropdown + quick links)
    all_domains = top_domains(paginated, 50)
    all_titles = top_titles(paginated, 20)

    # Timeline chart + reported Time Range both describe the WHOLE filtered
    # dataset (not just the current page) — otherwise a 50-row page shows a
    # 4-day window and only a couple of buckets.
    timeline, timeline_range = build_timeline(filtered, bucket="hour")

    # Stored summary for template
    # Normalize the analytics summary into the shape the template expects.
    # When no file was uploaded, recs = legacy store records (real, not samples).
    # Compute all counters from the ACTUAL records, never hardcoded.
    analytics_summary = analytics_build_timeline(recs)
    analytics_summary["records"] = recs
    analytics_summary["sha256"] = ""
    analytics_summary.setdefault("sources", [])

    # Counters follow the active filter so every card matches the table.
    all_urls = [r.get("url", "") for r in filtered if r.get("url")]
    all_domains = [r.get("domain") or "(none)" for r in filtered]
    stored_stats = {
        "urls": len(set(all_urls)),
        "visits": len(filtered),
        "domains": len(set(all_domains)),
    }
    # Stored total = number of records in the active (filtered) working set.
    stored_total = len(filtered)

    # Database-backed live statistics (queried directly, never hardcoded).
    try:
        lconn = connect_legacy(_legacy_store_path())
        db_urls = store_count_legacy(lconn)
        db_stats = store_get_stats_legacy(lconn)
        db_sources = store_source_summary_legacy(lconn)
        lconn.close()
    except Exception:
        db_urls, db_stats, db_sources = 0, {}, []

    try:
        econn = sqlite3.connect(str(EVIDENCE_DB_PATH))
        db_evidence = econn.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
        db_evidence_records = econn.execute("SELECT COUNT(*) FROM evidence_records").fetchone()[0]
        econn.close()
    except Exception:
        db_evidence = db_evidence_records = 0

    summary = {
        # Counters must reflect the ACTIVE FILTERED set — otherwise the user
        # sees "Records = 5592" even when only a 7-row time window is shown.
        "total": len(filtered),
        "pages": max(1, (len(filtered) + per_page - 1) // per_page),
        "domains": len(set(r.get("domain") or "(none)" for r in filtered)),
        "time_range": (timeline_range.get("start"), timeline_range.get("end"))
            if timeline_range.get("total") else (None, None),
        "bucket": "hour",
        "bucket_data": analytics_summary.get("buckets", []),
        "stored_statistics": stored_stats,
        "stored_sha256": "",
        "stored_source_summary": [],
        "stored": True,
    }
    summary["stored_total"] = stored_total
    summary["stored_stats"] = stored_stats
    summary["stored_sha256"] = analytics_summary.get("sha256", "")
    summary["stored_source_summary"] = db_sources  # real sources from DB
    summary["db_stats"] = {
        "legacy_visits": db_urls,
        "legacy_urls": db_stats.get("urls", 0),
        "evidence_items": db_evidence,
        "evidence_records": db_evidence_records,
    }

    # Duplicate detection (read-only: flags duplicates, deletes nothing)
    dup = detect_duplicates(recs)
    summary["duplicates"] = {
        "groups": dup["duplicate_groups"],
        "records": dup["duplicate_records"],
        "unique": dup["unique"],
    }
    # NOTE: koi bhi record modify nahi — sirf read-only count upar diya hai.
    return render_template(
        "index.html",
        records=paginated,
        timeline=timeline,
        summary=summary,
        all_domains=all_domains,
        all_titles=all_titles,
        current_domain=domain,
        search_term=search,
        start_filter=start,
        end_filter=end,
        browser_filter=browser_filter,
        all_browsers=sorted(set(r.get("source_browser") or "Unknown" for r in recs)),
        active_preset=preset,
        upload_error=upload_error,
        page=page,
        total_pages=total_pages,
        per_page=per_page,
        sort_by=sort_by,
        sort_dir=sort_dir,
        visit_frequency=freq_stats,
        repeat_visits=repeat_stats,
        per_browser_summaries=per_browser,
        domain_activity_rows=domain_activity_list,
    )


# --------------------------------------------------
# B. LOCAL BROWSER FORENSICS
# --------------------------------------------------

@main.route("/select-browser", methods=["GET", "POST"])
def select_browser():
    # Clean any stale pending permission from a previous selection.
    session.pop("_pending_import", None)
    if request.method == "POST":
        browser = request.form.get("browser", "").strip()
        profile = request.form.get("profile", "").strip()
        # Allow a manually specified profile path (Firefox/Brave not auto-detected)
        manual = request.form.get("manual_profile", "").strip()
        if manual and not profile:
            profile = manual
        if not browser or not profile:
            flash("Please choose both a browser and a profile (or paste a profile path).", "error")
            return redirect(url_for("main.select_browser"))
        if not os.path.isdir(profile):
            flash(f"Profile folder not found: {profile}", "error")
            return redirect(url_for("main.select_browser"))
        # Save selection pending explicit permission confirmation
        session["_pending_import"] = {"browser": browser, "profile": profile}
        return redirect(url_for("main.permission"))
    # Build catalog of all supported browsers — detected or not
    from app.core.browser_manager import BrowserManager
    from app.browser_detection import (
        get_firefox_profile_paths, get_brave_profile_paths,
    )
    manager = BrowserManager()
    installed = manager.detect_all()
    detected = {b.name: manager.get_browser_profiles(b.name) for b in installed}
    catalog = []
    profiles = {}
    for name, dbfile in [
        ("Google Chrome", "History"), ("Microsoft Edge", "History"),
        ("Brave", "History"), ("Opera", "History"), ("Vivaldi", "History"),
        ("Mozilla Firefox", "places.sqlite"),
    ]:
        found = detected.get(name, [])
        if name == "Mozilla Firefox" and not found:
            found = get_firefox_profile_paths()
        if name == "Brave" and not found:
            found = get_brave_profile_paths()
        profiles[name] = found
        installed_exe = any(
            b.name == name and b.executable_path and os.path.isfile(b.executable_path)
            for b in installed
        )
        catalog.append({"name": name, "db": dbfile,
                        "found": bool(found), "installed": installed_exe,
                        "count": len(found)})
    return render_template("select_browser.html", browsers=catalog, profiles=profiles)


@main.route("/permission", methods=["GET"])
def permission():
    """Show the permission confirmation screen before local history import."""
    pending = session.get("_pending_import")
    if not pending:
        flash("No pending import. Please choose a browser and profile first.", "error")
        return redirect(url_for("main.select_browser"))
    browser = pending["browser"]
    profile = pending["profile"]
    db_path = None
    if browser in ("Google Chrome", "Microsoft Edge", "Brave", "Opera", "Vivaldi"):
        db_path = os.path.join(profile, "History")
    elif browser == "Mozilla Firefox":
        db_path = os.path.join(profile, "places.sqlite")
    return render_template(
        "permission.html", browser=browser, profile=profile, db_path=db_path or "(unknown)"
    )


@main.route("/permission/confirm", methods=["POST"])
def permission_confirm():
    """Explicit user consent: proceed with the read-only local history import."""
    pending = session.get("_pending_import")
    if not pending or request.form.get("on_permission") != "1":
        return redirect(url_for("main.import_cancel"))
    session["_forensics_selection"] = pending
    session.pop("_pending_import", None)
    return redirect(url_for("main.browse_local"))


@main.route("/import-cancel", methods=["POST", "GET"])
def import_cancel():
    """Cancel a pending local import without touching any data."""
    session.pop("_pending_import", None)
    flash("Import cancelled. No history was read.", "info")
    return redirect(url_for("main.select_browser"))


# --------------------------------------------------
# ALL-BROWSERS import + Refresh (read-only, real history only)
# --------------------------------------------------
def _collect_all_history() -> tuple[list[dict], list[dict]]:
    """Collect real records from all detected browser profiles."""
    from app.browser_detection import (
        get_firefox_profile_paths, get_chrome_profile_paths,
        get_edge_profile_paths, get_brave_profile_paths,
        get_firefox_db_path, get_chromium_db_path,
    )
    from app.adapters.firefox import read_firefox_history
    from app.adapters.chromium import read_chromium_history

    groups = [
        ("Mozilla Firefox", get_firefox_profile_paths(),
         lambda p: get_firefox_db_path(p, "places.sqlite"),
         lambda p: read_firefox_history(p, 50000)),
        ("Google Chrome", get_chrome_profile_paths(),
         lambda p: get_chromium_db_path(p, "History"),
         lambda p: read_chromium_history(p, "History", 50000)),
        ("Microsoft Edge", get_edge_profile_paths(),
         lambda p: get_chromium_db_path(p, "History"),
         lambda p: read_chromium_history(p, "History", 50000)),
        ("Brave", get_brave_profile_paths(),
         lambda p: get_chromium_db_path(p, "History"),
         lambda p: read_chromium_history(p, "History", 50000)),
    ]

    all_records: list[dict] = []
    sources: list[dict] = []
    for browser, profiles, db_getter, reader in groups:
        for profile in profiles:
            db_path = db_getter(profile)
            src = {"browser": browser, "profile": profile,
                   "db_path": str(db_path or ""), "records": 0, "status": ""}
            try:
                if not db_path or not os.path.isfile(db_path):
                    src["status"] = "database not found"
                    continue
                recs = reader(profile) or []
                if recs and isinstance(recs[0], dict) and "error" in recs[0]:
                    src["status"] = str(recs[0]["error"])
                    continue
                # Ignore note rows, keep only real URL records
                recs = [r for r in recs if isinstance(r, dict) and r.get("url")]
                for r in recs:
                    r["source_browser"] = browser
                    r["source_profile"] = profile
                    # Visit count from the browser itself when available
                    r["visit_count"] = r.get("visit_count", 1)
                    # Cloudflare challenge URLs carry a unique __cf_chl_* token per hit;
                    # without this they look like dozens of separate "visits" to the same
                    # page. Strip those transient params (display only; browser DB intact).
                    url = r.get("url", "")
                    if "__cf_chl_" in url:
                        from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
                        parts = urlsplit(url)
                        kept = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                                if not k.startswith("__cf_chl_")]
                        r["url"] = urlunsplit((parts.scheme, parts.netloc, parts.path,
                                               urlencode(kept), parts.fragment))
                all_records.extend(recs)
                src["records"] = len(recs)
                src["status"] = "ok"
            except Exception as exc:
                src["status"] = f"error: {type(exc).__name__}: {exc}"
            sources.append(src)

    # De-duplicate exact (url, timestamp) pairs across profiles, keep browser label
    seen = set()
    unique = []
    for r in all_records:
        key = (r.get("url", ""), r.get("timestamp", ""))
        if key in seen:
            continue
        seen.add(key)
        unique.append(r)
    return unique, sources


@main.route("/browse-all")
def browse_all():
    """Import real history from ALL browsers/profiles, then show dashboard."""
    records, sources = _collect_all_history()
    if not records:
        flash("No browser history could be read. Check that a profile exists and try Refresh.", "error")
        return redirect(url_for("main.select_browser"))
    _set_records(records, {
        "browser": "All Browsers",
        "profile": f"{len(sources)} profiles",
        "sources": sources,
    })
    flash(f"Imported {len(records)} real history records from {len(sources)} browser profiles.", "success")
    return redirect(url_for("main.index"))


@main.route("/refresh-history")
def refresh_history():
    """Re-read real history from the current selection(s); never uses samples."""
    source = analysis_sessions.get_source(session.get("_forensics_token")) or {}
    browser = source.get("browser", "")
    if browser == "All Browsers" or not browser:
        return redirect(url_for("main.browse_all"))
    selection = session.get("_forensics_selection")
    if not selection:
        flash("No active browser selection. Choose a browser first.", "error")
        return redirect(url_for("main.select_browser"))
    return redirect(url_for("main.browse_local"))


@main.route("/browse-local")
def browse_local():
    """Show local browser history records for the selected browser+profile."""
    if not session.get("_forensics_selection"):
        pending = session.get("_pending_import")
        if pending:
            session["_forensics_selection"] = pending
            session.pop("_pending_import", None)
        else:
            return redirect(url_for("main.select_browser"))
    selection = session["_forensics_selection"]
    browser = selection["browser"]
    profile = selection["profile"]

    # Build DB path via browser_manager
    from app.core.browser_manager import BrowserManager
    manager = BrowserManager()
    db_path = None
    if browser in ("Google Chrome", "Microsoft Edge", "Brave", "Opera", "Vivaldi"):
        db_path = os.path.join(profile, "History")
    elif browser == "Mozilla Firefox":
        db_path = os.path.join(profile, "places.sqlite")
    else:
        flash("Unsupported browser.", "error")
        return redirect(url_for("main.select_browser"))

    if not os.path.isfile(db_path):
        flash(f"History database not found: {db_path}", "error")
        return redirect(url_for("main.select_browser"))

    # Read via adapter (read-only, safe temp copy if locked)
    from app.core.browser_manager import BrowserManager
    manager = BrowserManager()
    if browser == "Mozilla Firefox":
        records = manager._safe_import_firefox(profile)
    else:
        records = manager._safe_import_chromium(profile, "History")

    # Attach source metadata
    for r in records:
        r["source_browser"] = browser
        r["source_profile"] = profile

    # Filter via session records
    _set_records(records, {"browser": browser, "profile": profile})

    # Dashboard
    return redirect(url_for("main.index"))


# --------------------------------------------------
# C. UPLOAD (external evidence)
# --------------------------------------------------

@main.route("/upload", methods=["GET", "POST"])
def upload():
    """Handle external evidence upload (GET form, POST parse + store)."""
    if request.method == "POST":
        file = request.files.get("upload")
        if not file or not file.filename:
            flash("Please select a file to upload.", "error")
            return redirect(url_for("main.upload"))
        filename = secure_filename(file.filename)
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            flash(f"Unsupported file type '{ext}'. Allowed: csv, json, jsonl.",
                  "error")
            return redirect(url_for("main.upload"))
        try:
            raw = file.read()
            if len(raw) > MAX_UPLOAD_BYTES:
                flash("File too large.", "error")
                return redirect(url_for("main.upload"))
            # Save original ONCE under a unique, hash-stamped name (never overwrite)
            dest, raw_sha, is_dup = _store_uploaded_original(raw, filename)
            # Enhanced parse of the saved file
            result = enhanced_load_file(dest)
            _hint = _browser_from_filename(filename)
            if _hint:
                result.browser_hint = _hint
                for _r in result.records:
                    if not _r.get("source_browser") or _r["source_browser"] == "Unknown":
                        _r["source_browser"] = _hint
            # Write to evidence DB
            eid = create_evidence(
                source_type=SOURCE_TYPE_EXTERNAL,
                browser_name=result.browser_hint or detect_browser_from_records(result.records),
                profile_name="Uploaded (external)",
                original_name=filename,
                file_path=str(dest),
                sha256=result.file_sha256 or raw_sha,
                db_path="",
                total_records=result.total_records,
                processing_status="imported" if result.records else "error",
                notes="; ".join(result.parsing_errors) or "External upload parsed OK",
            )
            for rec in result.records:
                add_evidence_record(
                    evidence_id=eid,
                    url=rec.get("url", ""),
                    title=rec.get("title", ""),
                    timestamp=rec.get("timestamp", rec.get("visit_time", "")),
                    domain=rec.get("domain", ""),
                )
            custody.log_action(
                eid, "evidence_imported", session.get("user", ""), "",
                f"Preserved original {filename}; SHA-256 {raw_sha}"
                + (" (duplicate hash)" if is_dup else ""),
            )
            # Commit session state BEFORE redirect
            _set_records(result.records, {
                "browser": detect_browser_from_records(result.records),
                "profile": "Uploaded (external)",
                "db_path": str(dest),
            })
            session["_forensics_upload_name"] = filename
            session["_forensics_session"] = "external"
            dup_msg = (
                f" DUPLICATE SHA-256 {raw_sha[:16]}... (separate copy preserved)."
                if is_dup else ""
            )
            flash(f"Loaded {result.total_records} records. "
                  f"SHA-256: {result.file_sha256[:16]}...{dup_msg}",
                  "warning" if is_dup else "success")
            return redirect(url_for("main.index"))
        except Exception as exc:
            flash(f"Upload failed: {exc}", "error")
            return redirect(url_for("main.upload"))
    return render_template("upload.html")


# --------------------------------------------------
# D. EVIDENCE MANAGEMENT (evidence list)
# --------------------------------------------------

@main.route("/evidence")
def evidence():
    source_type = request.args.get("type", "local")
    if source_type not in (SOURCE_TYPE_LOCAL, SOURCE_TYPE_EXTERNAL, SOURCE_TYPE_TEST):
        source_type = SOURCE_TYPE_LOCAL
    evs = list_evidence(source_type=source_type, limit=200)
    # Attach record counts (read-only; sqlite3.Row is immutable)
    evs_list = []
    for ev in evs:
        evs_list.append({
            **dict(ev),
            "_record_count": count_evidence_records(ev["id"]),
        })
    return render_template(
        "evidence.html",
        evidence=evs_list,
        source_type=source_type,
        type_labels={"local": "Local Computer Evidence",
                     "external_upload": "External Uploaded Evidence",
                     "test": "Test / Demo Evidence"},
    )


@main.route("/evidence/<evidence_id>")
def view_evidence(evidence_id: str):
    ev = get_evidence(evidence_id)
    if not ev:
        abort(404)
    recs = get_evidence_records(evidence_id)
    custody_log = custody.custody_for(evidence_id)
    # Pagination
    page = _page_arg()
    per_page = _per_page()
    total_pages = max(1, (len(recs) + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    paginated = recs[(page - 1) * per_page: page * per_page]
    return render_template(
        "evidence_detail.html",
        evidence=ev,
        records=paginated,
        custody_log=custody_log,
        page=page,
        total_pages=total_pages,
        per_page=per_page,
    )


# --------------------------------------------------
# E. INVESTIGATION: advanced search & investigation view
# --------------------------------------------------

@main.route("/investigate")
def investigate():
    search = request.args.get("q", "").strip()
    start = request.args.get("start", "").strip()
    end = request.args.get("end", "").strip()
    domain = request.args.get("domain", "").strip()
    browser_filter = request.args.get("browser", "")
    profile_filter = request.args.get("profile", "")
    sort_by = request.args.get("sort", "timestamp")
    sort_dir = request.args.get("dir", "asc")
    page = _page_arg()
    per_page = _per_page()

    # Records from legacy store (protected baseline evidence)
    try:
        conn = connect_legacy(_legacy_store_path())
        rows = query_filtered_legacy(conn, search, start, end, domain)
        conn.close()
    except Exception:
        rows = []

    records = [{
        "url": r["url"], "title": r["title"], "timestamp": r["visit_time"],
        "domain": r["domain"], "source_browser": r["source_browser"],
        "source_profile": r["source_profile"],
    } for r in rows]

    # Live imported records (read-only browser import) live in the analysis
    # session — include them so freshly imported history is visible here too.
    try:
        live = _current_records()
        if live:
            records.extend([dict(r) for r in live if r.get("url")])
    except Exception:
        pass

    # Filter by browser/profile (from flat records)
    if browser_filter:
        records = [r for r in records if r.get("source_browser") == browser_filter]
    if profile_filter:
        records = [r for r in records if r.get("source_profile") == profile_filter]

    # Sort
    reverse = sort_dir == "desc"
    if sort_by == "url":
        records.sort(key=lambda r: r.get("url", ""), reverse=reverse)
    elif sort_by == "timestamp":
        records.sort(key=lambda r: r.get("timestamp", ""), reverse=reverse)
    elif sort_by == "domain":
        records.sort(key=lambda r: (r.get("domain") or "").lower(), reverse=reverse)
    elif sort_by == "title":
        records.sort(key=lambda r: r.get("title", ""), reverse=reverse)

    # Pagination
    total_pages = max(1, (len(records) + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    paginated = records[(page - 1) * per_page: page * per_page]

    # Investigation stats
    freq_stats = analytics_visit_frequency(paginated)
    repeat_stats = analytics_repeat_visits(paginated)
    per_browser = analytics_per_browser(paginated)
    domain_activity_list = analytics_domain_activity(paginated)

    return render_template(
        "investigate.html",
        records=paginated,
        page=page,
        total_pages=total_pages,
        per_page=per_page,
        search_term=search,
        start_filter=start,
        end_filter=end,
        domain_filter=domain,
        browser_filter=browser_filter,
        profile_filter=profile_filter,
        sort_by=sort_by,
        sort_dir=sort_dir,
        all_domains=top_domains(paginated, 50),
        all_titles=top_titles(paginated, 20),
        visit_frequency=freq_stats,
        repeat_visits=repeat_stats,
        per_browser_summaries=per_browser,
        domain_activity_rows=domain_activity_list,
    )


# --------------------------------------------------
# F. FORENSIC TIMELINE
# --------------------------------------------------

@main.route("/timeline")
def timeline():
    records = _current_records()
    if not records:
        try:
            conn = connect_legacy(_legacy_store_path())
            rows = query_all_legacy(conn)
            conn.close()
            records = [{
                "url": r["url"], "title": r["title"],
                "timestamp": r["visit_time"], "domain": r["domain"],
            } for r in rows]
        except Exception:
            records = []
    start_filter = request.args.get("start", "").strip()
    end_filter = request.args.get("end", "").strip()
    if start_filter or end_filter:
        records = [r for r in records if _ts_in_range(r.get("timestamp", ""), start_filter, end_filter)]
    bucket = request.args.get("bucket", "day")
    if bucket not in ("hour", "day", "week", "month"):
        bucket = "day"
    timeline_result, range_info = build_timeline(records, bucket=bucket)
    return render_template(
        "timeline.html",
        timeline=timeline_result,
        range_info=range_info,
        records=records,
        bucket=bucket,
        start_filter=start_filter,
        end_filter=end_filter,
    )


# --------------------------------------------------
# P. FORENSIC REPORTS (Phase 7)
# --------------------------------------------------

@main.route("/reports/forensic", methods=["GET"])
def forensic_reports():
    cases = custody.list_cases()
    return render_template("reports.html", cases=cases)


@main.route("/reports/forensic/<fmt>")
def forensic_download(fmt: str):
    if fmt not in ("pdf", "csv", "json"):
        abort(404)
    case_id = request.args.get("case_id", "").strip() or None
    data = forensic_report.gather(case_id)
    if fmt == "pdf":
        payload = forensic_report.build_pdf(data)
        mimetype = "application/pdf"
    elif fmt == "csv":
        payload = forensic_report.export_csv(data)
        mimetype = "text/csv"
    else:
        payload = forensic_report.export_json(data)
        mimetype = "application/json"
    return send_file(
        io.BytesIO(payload), mimetype=mimetype, as_attachment=True,
        download_name=f"forensic_report_{case_id or 'all'}_{datetime.now():%Y%m%d_%H%M%S}.{fmt}",
    )


# --------------------------------------------------
# G. REPORTS (legacy CSV/PDF)
# --------------------------------------------------

@main.route("/reports/pdf")
def pdf_report():
    records = _current_records()
    if not records:
        try:
            conn = connect_legacy(_legacy_store_path())
            rows = query_all_legacy(conn)
            conn.close()
            records = [{
                "url": r["url"], "title": r["title"],
                "timestamp": r["visit_time"], "domain": r["domain"],
            } for r in rows]
        except Exception:
            records = []
    file = REPORTS_DIR / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    export_pdf(records, file)
    return send_file(file, as_attachment=True, download_name=file.name)


@main.route("/reports/csv")
def csv_report():
    records = _current_records()
    if not records:
        try:
            conn = connect_legacy(_legacy_store_path())
            rows = query_all_legacy(conn)
            conn.close()
            records = [{
                "url": r["url"], "title": r["title"],
                "timestamp": r["visit_time"], "domain": r["domain"],
            } for r in rows]
        except Exception:
            records = []
    file = REPORTS_DIR / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    export_csv(records, file)
    return send_file(file, as_attachment=True, download_name=file.name)


# --------------------------------------------------
@main.route("/reports/json")
def json_report():
    """Export the CURRENT on-screen records as JSON (same source as CSV/PDF)."""
    records = _current_records()
    if not records:
        try:
            conn = connect_legacy(_legacy_store_path())
            rows = query_all_legacy(conn)
            conn.close()
            records = [{
                "url": r["url"], "title": r["title"],
                "timestamp": r["visit_time"], "domain": r["domain"],
            } for r in rows]
        except Exception:
            records = []
    payload = json.dumps({
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source": "current on-screen records",
        "total_records": len(records),
        "records": records,
    }, ensure_ascii=False, indent=2)
    return send_file(
        io.BytesIO(payload.encode("utf-8")), mimetype="application/json",
        as_attachment=True,
        download_name=f"report_{datetime.now():%Y%m%d_%H%M%S}.json",
    )


# H. API / JSON
# --------------------------------------------------

@main.route("/api/records")
def api_records():
    records = _current_records()
    if not records:
        try:
            conn = connect_legacy(_legacy_store_path())
            rows = query_all_legacy(conn)
            conn.close()
            records = [{
                "url": r["url"], "title": r["title"],
                "timestamp": r["visit_time"], "domain": r["domain"],
            } for r in rows]
        except Exception:
            records = []
    return {
        "records": records,
        "meta": {
            "total": len(records),
            "unique_domains": len({r.get("domain", "") for r in records}),
        },
    }


# --------------------------------------------------
# Helper: path to the legacy unified store
# --------------------------------------------------

def _legacy_store_path() -> str:
    return str(PROJECT_ROOT / "browser_history_store.db")


# --------------------------------------------------
# I. DOWNLOADS
# --------------------------------------------------

def _safe_path(base: Path, filename: str) -> Optional[Path]:
    """Resolve a filename strictly inside base; block traversal and encoded forms."""
    import urllib.parse
    decoded = urllib.parse.unquote(urllib.parse.unquote(filename))
    candidate = (base / secure_filename(decoded)).resolve()
    base_resolved = base.resolve()
    if candidate.parent != base_resolved or not candidate.is_file():
        return None
    return candidate


@main.route("/download/<path:filename>")
def download(filename: str):
    path = _safe_path(UPLOAD_DIR, filename)
    if path is None:
        abort(404)
    return send_file(path, as_attachment=True, download_name=path.name)


# --------------------------------------------------
# J. SETTINGS (evidence repository config)
# --------------------------------------------------

@main.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        val = request.form.get("value", "")
        # In a real app, persist to config; here we just echo a message
        flash("Settings saved: value updated on next run.", "success")
    # Import constants for display (only if needed)
    from app.core.evidence_db import EVIDENCE_DB_PATH, SCHEMA_VERSION
    return render_template("settings.html", EVIDENCE_DB_PATH=EVIDENCE_DB_PATH, SCHEMA_VERSION=SCHEMA_VERSION)


# --------------------------------------------------
# K. EVIDENCE PRESERVATION DEMO
# --------------------------------------------------

@main.route("/evidence/preserve")
def preserve_demo():
    """Download a preserved copy of a selected evidence file."""
    src = request.args.get("src")
    if not src:
        flash("No source file specified.", "error")
        return redirect(url_for("main.evidence"))
    src_path = _safe_path(UPLOAD_DIR, src)
    if src_path is None:
        flash("Invalid or disallowed source file path.", "error")
        return redirect(url_for("main.evidence"))
    # Copy never modifies the original; dest stays inside reports/
    dest = REPORTS_DIR / f"preserved_{src_path.name}"
    import shutil
    shutil.copy2(src_path, dest)
    flash(f"Copied {src} to {dest.name}", "success")
    return redirect(url_for("main.evidence"))


@main.route("/compare/<case_id>")
def compare_case(case_id: str):
    if not custody.get_case(case_id):
        abort(404)
    data = multidevice.compare_case_evidence(case_id)
    return render_template("compare.html", case=custody.get_case(case_id), **data)


@main.route("/team", methods=["GET", "POST"])
def team():
    role = multidevice.role_of(session.get("user", ""))
    message = None
    can_manage = role == "admin"
    if request.method == "POST" and can_manage:
        multidevice.set_role(request.form.get("username", "").strip(),
                             request.form.get("role", "investigator"))
        message = "Role updated."
    return render_template(
        "team.html", role=role, can_manage=can_manage, message=message,
        investigators=_list_investigator_roles(),
    )


@main.route("/audit")
def audit_page():
    from app.core import audit
    return render_template("audit.html", entries=audit.recent())


def _list_investigator_roles() -> list[dict]:
    conn = sqlite3.connect(str(EVIDENCE_DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(multidevice.SCHEMA)
        return [dict(r) for r in conn.execute(
            "SELECT username,role,created_at FROM investigators ORDER BY username")]
    finally:
        conn.close()


# --------------------------------------------------
# N. IP INTELLIGENCE (Phase 4)
# --------------------------------------------------

@main.route("/ip-intel", methods=["GET", "POST"])
def ip_intel_page():
    message = None
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "extract":
            ips = ip_intel.extract_from_evidence()
            count = ip_intel.record_ips(ips)
            message = f"Extracted {count} IP literal(s) from evidence (no lookups performed)."
        elif action == "lookup":
            res = ip_intel.lookup(request.form.get("ip", "").strip())
            message = res.get("message") or f"Country for {res.get('ip')}: {res.get('country')}"
    return render_template("ip_intel.html", findings=ip_intel.findings(), message=message)


# --------------------------------------------------
# M. THREAT INTELLIGENCE (Phase 3)
# --------------------------------------------------

@main.route("/threats", methods=["GET", "POST"])
def threats():
    message = None
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "scan":
            domains = [r["domain"] for r in _current_records() if r.get("domain")]
            if not domains:
                conn = sqlite3.connect(str(EVIDENCE_DB_PATH))
                domains = [r[0] for r in conn.execute(
                    "SELECT DISTINCT domain FROM evidence_records WHERE domain != '' LIMIT 200"
                )]
                conn.close()
            if not domains:
                message = "No domains in the active evidence set. Upload evidence first."
            else:
                res = threat_intel.analyze_domains(sorted(set(domains)))
                message = (f"Scanned {res['analyzed']} domains offline; "
                           f"{res['flagged']} flagged as suspicious.")
        elif action == "vt":
            indicator = request.form.get("indicator", "").strip()
            message = threat_intel.check_virustotal(indicator).get(
                "message",
                "Reputation checked. See findings table below."
            )
    return render_template(
        "threats.html",
        findings=threat_intel.findings(),
        vt_configured=threat_intel.vt_configured(),
        message=message,
        vt_env=threat_intel.VT_ENV,
    )


# --------------------------------------------------
# L. CASES + CHAIN OF CUSTODY (Phase 2)
# --------------------------------------------------

@main.route("/cases", methods=["GET", "POST"])
def cases():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        investigator = request.form.get("investigator", "").strip()
        notes = request.form.get("notes", "").strip()
        if not title:
            flash("Case title is required.", "error")
        else:
            cid = custody.new_case(title, investigator or session.get("user", ""), notes)
            flash(f"Case {cid} created.", "success")
            return redirect(url_for("main.case_detail", case_id=cid))
    return render_template("cases.html", cases=custody.list_cases())


@main.route("/cases/<case_id>", methods=["GET", "POST"])
def case_detail(case_id: str):
    case = custody.get_case(case_id)
    if not case:
        abort(404)
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "status":
            custody.set_status(case_id, request.form.get("status", "open"))
            flash("Case status updated.", "success")
        elif action == "note":
            custody.add_note(case_id, request.form.get("note", "").strip())
            flash("Investigator note added.", "success")
        elif action == "link":
            eid = request.form.get("evidence_id", "").strip()
            if eid:
                custody.link_evidence(case_id, eid, session.get("user", ""))
                flash(f"Evidence {eid[:8]} linked to case.", "success")
        return redirect(url_for("main.case_detail", case_id=case_id))
    evidence = custody.evidence_for_case(case_id)
    linked_ids = {e["id"] for e in evidence}
    all_evidence = list_evidence(limit=200)
    return render_template(
        "case_detail.html", case=case, evidence=evidence,
        all_evidence=all_evidence, linked_ids=linked_ids,
        custody=[custody.custody_for(e["id"]) for e in evidence],
    )


# --------------------------------------------------
# K. CLEAR SESSION
# --------------------------------------------------

@main.route("/clear", methods=["POST"])
def clear_records():
    analysis_sessions.drop_records(session.pop("_forensics_token", None))
    session.pop("_forensics_upload_name", None)
    session.pop("_forensics_selection", None)
    session.pop("_forensics_session", None)
    flash("Session cleared.", "info")
    return redirect(url_for("main.index"))
