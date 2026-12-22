# Enhanced evidence upload with format detection, validation, SHA-256, and
# duplicate detection. This combines the original parser with evidence metadata
# and duplicate handling.
#
# Features:
#   - CSV and JSON input
#   - Automatic format detection
#   - Data validation (no silently discarded records)
#   - SHA-256 hash of the uploaded file
#   - Browser identification where possible
#   - Original filename tracking
#   - Upload date/time attachment
#   - Duplicate detection (same URL+timestamp across sources flagged)
#   - Original uploaded file preserved byte-for-byte unchanged

from __future__ import annotations

import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.parser import parse_json, parse_csv, detect_format

# Canonical record fields
RECORD_FIELDS = ("url", "title", "timestamp", "domain")


def _sha256_of_file(filepath: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """SHA-256 of a file as uppercase hex (avoids loading the whole file)."""
    h = hashlib.sha256()
    with open(filepath, "rb") as fh:
        while True:
            block = fh.read(chunk_size)
            if not block:
                break
            h.update(block)
    return h.hexdigest().upper()


def _sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def _parse_timestamp(value: Any) -> str:
    """Normalise a timestamp to a human-readable string."""
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    return text


def normalise_records(records: list[dict]) -> list[dict]:
    """Normalise raw records into a flat list of dicts for querying."""
    normalized = []
    for rec in records:
        url = (rec.get("url") or "").strip()
        if not url:
            continue
        normalized.append({
            "url": url,
            "title": rec.get("title") or "Unknown",
            "timestamp": _parse_timestamp(rec.get("timestamp")),
            "domain": str(rec.get("domain") or "").strip().lower(),
            "source_browser": str(rec.get("source_browser") or "Unknown"),
            "source_profile": str(rec.get("source_profile") or ""),
        })
    return normalized


def detect_duplicates(records: list[dict]) -> dict[int, list[int]]:
    """
    Identify duplicate records by (url, timestamp).

    Returns a mapping of record index -> list of duplicate indexes found.
    """
    from collections import defaultdict
    index_by_key: dict[tuple[str, str], list[int]] = defaultdict(list)
    for i, rec in enumerate(records):
        key = (rec.get("url", ""), rec.get("timestamp", ""))
        index_by_key[key].append(i)

    duplicates: dict[int, list[int]] = {}
    for idxs in index_by_key.values():
        if len(idxs) > 1:
            for idx in idxs:
                duplicates[idx] = [j for j in idxs if j != idx]
    return duplicates


def analyse_duplicates(records: list[dict]) -> dict[str, Any]:
    """Summarise duplicate counts for reporting."""
    dups = detect_duplicates(records)
    from collections import Counter
    dup_counts = Counter(len(v) for v in dups.values())
    return {
        "total_records": len(records),
        "duplicate_records": len(dups),
        "unique_urls": len({r.get("url", "") for r in records if r.get("url", "")}),
        "duplicate_groups": len(dup_counts),
        "duplicate_group_sizes": dict(dup_counts),
    }


class UploadResult:
    """Container for upload results (records + metadata + errors)."""

    def __init__(self) -> None:
        self.records: list[dict] = []
        self.file_sha256: str = ""
        self.original_name: str = ""
        self.uploaded_at: str = ""
        self.total_records: int = 0
        self.duplicate_groups: int = 0
        self.duplicate_records: int = 0
        self.errors: list[str] = []
        self.parsing_errors: list[str] = []
        self.browser_hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_name": self.original_name,
            "uploaded_at": self.uploaded_at,
            "file_sha256": self.file_sha256,
            "total_records": self.total_records,
            "duplicate_records": self.duplicate_records,
            "duplicate_groups": self.duplicate_groups,
            "browser_hint": self.browser_hint,
            "errors": self.errors,
            "parsing_errors": self.parsing_errors,
            "records": self.records,
        }


def load_file(
    filepath: str | Path,
) -> UploadResult:
    """
    Load and validate a browser history file (CSV or JSON).

    Returns an UploadResult containing the records plus metadata and any
    parsing errors. Never silently discards invalid records.
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    raw = path.read_bytes()
    original_name = path.name
    uploaded_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    file_sha256 = _sha256_of_file(path)

    result = UploadResult()
    result.file_sha256 = file_sha256
    result.original_name = original_name
    result.uploaded_at = uploaded_at

    # ---- Format detection ----
    fmt = detect_format(raw.decode("utf-8-sig", errors="replace"))

    if fmt == "json":
        try:
            data = json.loads(raw.decode("utf-8-sig", errors="replace"))
            records = parse_json(data)
        except json.JSONDecodeError as exc:
            result.parsing_errors.append(f"JSON syntax error: {exc}")
            records = []
    else:
        try:
            text = raw.decode("utf-8-sig", errors="replace")
            records = parse_csv(text)
        except Exception as exc:
            result.parsing_errors.append(f"CSV parse error: {exc}")
            records = []

    # ---- Normalise + validate ----
    for rec in records:
        if not isinstance(rec, dict):
            result.errors.append("Record is not a dictionary; skipped")
            continue
        url = str(rec.get("url", "") or "").strip()
        title = str(rec.get("title", "") or "").strip()
        timestamp = _parse_timestamp(rec.get("timestamp"))
        domain = str(rec.get("domain", "") or "").strip().lower()
        if not url:
            result.errors.append(f"Record missing URL: {rec}")
            continue
        result.records.append({
            "url": url,
            "title": title or "Unknown",
            "timestamp": timestamp,
            "domain": domain or re.search(r"https?://([^/]+)", url, re.I)
                     and re.search(r"https?://([^/]+)", url, re.I).group(1).lower() or "",
            "source_browser": str(rec.get("source_browser") or "Unknown"),
            "source_profile": str(rec.get("source_profile") or ""),
        })

    result.total_records = len(result.records)
    result.duplicate_groups = analyse_duplicates(result.records)["duplicate_groups"]
    result.duplicate_records = analyse_duplicates(result.records)["duplicate_records"]
    result.browser_hint = detect_browser_from_records(result.records)
    return result


def load_bytes(raw: bytes) -> UploadResult:
    """Load from raw bytes (used for uploads)."""
    path = Path("upload_temp") / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.bin"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    result = load_file(path)
    path.unlink(missing_ok=True)
    return result


def detect_browser_from_records(records: list[dict]) -> str:
    """Guess the source browser from the records (if any have source tags)."""
    if not records:
        return "Unknown"
    from collections import Counter
    browsers = Counter(r.get("source_browser", "Unknown") for r in records)
    if browsers:
        return browsers.most_common(1)[0][0]
    # Heuristic from URLs
    for rec in records:
        url = rec.get("url", "").lower()
        if "bing.com" in url or "microsoft.com" in url:
            return "Microsoft Edge"
    if "mozilla" in str(records[0].get("title", "")) or "firefox" in str(records[0].get("title", "")):
        return "Mozilla Firefox"
    return "Unknown"


def detect_browser_from_filepath(filepath: str | Path) -> str:
    """Guess browser from the filename or file content."""
    name = str(filepath).lower()
    if "edge" in name or "microsoft" in name:
        return "Microsoft Edge"
    if "firefox" in name or "mozilla" in name:
        return "Mozilla Firefox"
    return "Unknown"
