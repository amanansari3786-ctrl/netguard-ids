# Browser history parser — supports Chrome JSON export and generic CSV.
# Parses records, keeps only required fields, and adds derived fields
# (date, time, domain, hour) used by the dashboard.

import csv
import json
import re
from pathlib import Path


def detect_format(raw_text: str) -> str:
    """Guess file format from content (JSON vs CSV)."""
    sample = raw_text.lstrip()[:64].lower()
    if sample.startswith("{") or sample.startswith("["):
        return "json"
    if "," in sample or "url" in sample or "time" in sample:
        return "csv"
    return "json"  # fallback


def _extract_url(record):
    """Safely pull the URL field from a normalized record dict."""
    for key in ("url", "URL", "website", "Website", "href", "page_url"):
        if key in record and record[key]:
            return str(record[key])
    return ""


def _extract_title(record):
    """Safely pull the title field from a normalized record dict."""
    for key in ("title", "Title", "name", "Name", "page_title", "Page Title"):
        if key in record and record[key]:
            return str(record[key])
    return ""


def _extract_timestamp(record):
    """Safely pull a timestamp-like field from a record dict."""
    for key in ("date_last_visited", "Date Last Visited", "last_visit_time",
                "visit_time", "timestamp", "time", "date", "datetime",
                "visit_time_msec", "start_time", "time_visited"):
        if key in record and record[key]:
            return str(record[key])
    return ""


def _extract_domain(record):
    """Safely pull domain field, or infer from URL."""
    for key in ("domain", "Domain", "host", "Host", "website_domain"):
        if key in record and record[key]:
            return str(record[key])
    return ""


def parse_json(data):
    """Parse Chrome-style JSON history records."""
    records = []
    if isinstance(data, dict):
        for key in ("items", "history", "records", "data", "results", "entries"):
            val = data.get(key)
            if isinstance(val, list):
                data = val
                break
        else:
            data = [data]
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            records.append({
                "url": _extract_url(item),
                "title": _extract_title(item),
                "timestamp": _extract_timestamp(item),
                "domain": _extract_domain(item),
            })
    return records


def parse_csv(raw_text):
    """Parse a CSV file with browser history columns.

    IMPORTANT: row keys from csv.DictReader are the ORIGINAL header names,
    but we build a LOWERCASED lookup list to match semantically. So we must
    map through original_fields, not the lowercased names.
    """
    records = []
    try:
        lines = raw_text.encode("utf-8-sig").decode("utf-8-sig", errors="replace").splitlines()
        # Auto-detect delimiter: Brave exports are TAB-separated, others comma.
        header_line = lines[0] if lines else ""
        delimiter = "\t" if header_line.count("\t") >= header_line.count(",") else ","
        reader = csv.DictReader(lines, delimiter=delimiter)
        original_fields = list(reader.fieldnames or [])

        for row in reader:
            # --- URL ---
            url = ""
            for key in original_fields:
                if key and "url" in key.lower() and not url:
                    url = row.get(key, "") or ""
            if not url:
                for key in row:
                    if key and "url" in key.lower() and not url:
                        url = row.get(key, "") or ""
            if not url:
                continue

            # --- Title ---
            title = ""
            for key in original_fields:
                if key and "title" in key.lower() and not title:
                    title = row.get(key, "") or ""
            if not title:
                for key in row:
                    if key and "title" in key.lower() and not title:
                        title = row.get(key, "") or ""

            # --- Timestamp ---
            timestamp = ""
            for key in original_fields:
                if key and "time" in key.lower() and not timestamp:
                    timestamp = row.get(key, "") or ""
            if not timestamp:
                for key in original_fields:
                    if key and "date" in key.lower() and not timestamp:
                        timestamp = row.get(key, "") or ""
            if not timestamp:
                timestamp = row.get("timestamp", "") or row.get("date", "") or ""

            # --- Domain: prefer a 'domain' header, else extract from URL ---
            domain = ""
            for key in original_fields:
                if key and "domain" in key.lower() and not domain:
                    domain = row.get(key, "") or ""
            if not domain:
                for key in original_fields:
                    if key and "host" in key.lower() and not domain:
                        domain = row.get(key, "") or ""
            if not domain:
                # Fallback: extract domain from URL
                m = re.search(r"https?://([^/]+)", url)
                if m:
                    domain = m.group(1)
            # Normalize domain: remove trailing slash and leading 'www.'
            if domain:
                domain = domain.rstrip("/")
                if domain.startswith("www."):
                    domain = domain[4:]
                domain = domain.lower()

            records.append({
                "url": str(url).strip(),
                "title": str(title).strip(),
                "timestamp": str(timestamp).strip(),
                "domain": str(domain).strip(),
            })
    except Exception as exc:
        raise ValueError(f"CSV parse error: {exc}")

    return records


def normalize_records(records):
    """Normalize raw records into a flat list of dicts we can query."""
    normalized = []
    for rec in records:
        url = (rec.get("url") or "").strip()
        if not url:
            continue
        normalized.append({
            "url": url,
            "title": rec.get("title") or rec.get("domain") or "Unknown",
            "timestamp": rec.get("timestamp") or "",
            "domain": rec.get("domain") or "",
        })
    return normalized


def load_from_file(filepath):
    """Load and parse a browser history file (CSV or JSON)."""
    path = Path(filepath)
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    fmt = detect_format(raw)
    if fmt == "json":
        try:
            data = json.loads(raw)
            records = parse_json(data)
        except Exception as exc:
            raise ValueError(f"JSON parse error: {exc}")
    else:
        records = parse_csv(raw)
    return normalize_records(records)


def load_from_bytes(raw_bytes: bytes) -> list:
    """Load and parse browser history from raw bytes (CSV or JSON)."""
    raw = raw_bytes.decode("utf-8-sig", errors="replace")
    fmt = detect_format(raw)
    if fmt == "json":
        try:
            data = json.loads(raw)
            records = parse_json(data)
        except Exception as exc:
            raise ValueError(f"JSON parse error: {exc}")
    else:
        records = parse_csv(raw)
    return normalize_records(records)
